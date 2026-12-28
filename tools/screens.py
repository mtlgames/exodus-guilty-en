"""The marker tour's screens (tools/marker_check.py) on the English disc: work/qa/screens/<name>/.

Addresses of EXE strings are read from the built EXE's pointers, and each probe fails when the text it is meant to
show was not printed. The save screen forces the longest memory card title (Present, Kasumi, 99:59).

Usage (repo root, after tools/build.py): python -X utf8 tools/screens.py [NAME ..]
"""
import struct
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import build
import cdimg
import exe_text
import marker_check
import scjm
import sdlz

ROOT = marker_check.ROOT
QA = ROOT / "work/qa/screens"
TREE = ROOT / "work/qa/disc"
LATER = 3000
# The password board with the English cells: L, A, V, A (tools/markers.py CELLS), then confirm (cell 100 = start).
EXTRA = [("reload", "menu_save", 8800, "", "--sav work/qa/screens/save/memcard1.mcd --shots 7800")]
# Original file offsets of the EXE strings the probes redirect or watch.
STATUS, PLACE, CONFIRM, RETRY, PROMPT, ERA_MENU = 0x0C24, 0x339C, 0x3138, 0x314C, 0x266C, 0x3198
# What each screen must print: EXE string offsets, or script record ids.
SHOWN = {
    "talk": ["A020_0056"], "book": ["A020_0045"], "choice": ["A330_0083"], "answer": [], "reject": [],
    "save": [0x3198, 0x30BC, 0x2844, 0x2590], "gear": ["B050_0105"], "submenu": ["B050_0149", "B050_0152"],
    "status": [STATUS], "place": [PLACE], "items": [0x1844, 0x3058], "option": [0x0998], "inventory": [0x3094],
    "map": [0x29D4], "log": ["A010_0057"], "confirm": [CONFIRM], "retry": [RETRY], "reload": [0x2844],
}
LOGGED = {"answer": ["answer 1"], "reject": ["answer 0"], "reload": ["save regions 3 56 56"]}
TITLE = "ＥＧ（０）　Ｐｒｅｓｅｎｔ　Ｋａｓｕｍｉ　９９：５９"


class Disc:
    def __init__(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "work", prefix="screens-") as folder:
            build.run_tool(folder, "dumpsxiso", "-x", TREE, "-s", "layout.xml", build.OUTPUT.with_suffix(".cue"))
        self.exe = (TREE / cdimg.EXE.name).read_bytes()
        self.original = cdimg.EXE.read_bytes()
        self.refs = exe_text.references(self.original)
        self.found = {n[:-4]: (s, z) for _, n, s, z in cdimg.entries(self.exe) if n.endswith(".SBN")}

    def address(self, offset):
        """Where the built EXE's first pointer to this original string leads."""
        slots = [int(x, 16) for x in self.refs[offset][0].split("+")]
        if len(slots) == 1:
            return struct.unpack_from("<I", self.exe, slots[0])[0]
        return (struct.unpack_from("<H", self.exe, slots[0])[0] << 16) + struct.unpack_from("<h", self.exe, slots[1])[0]

    def script(self, name):
        sector, size = self.found[name]
        with (TREE / cdimg.IMG.name).open("rb") as img:
            img.seek(sector * cdimg.SECTOR)
            return scjm.Script(sdlz.decompress(img.read(size)))

    def printed(self, what):
        """The start of the string as tools/probes/boxes.lua logs it."""
        if isinstance(what, str):
            name, index = what.split("_")
            data = self.script(name).texts()[int(index)][1]
        else:
            at = self.address(what) - exe_text.BASE
            data = self.exe[at:self.exe.index(0, at)].split(b"\n")[0]  # stored menus print line by line
        data = data[:16]
        if not data:
            raise ValueError(f"{what}: empty string on the disc")
        return "".join(chr(x) if 32 <= x < 128 else "." for x in data)


def variables(disc, name, given):
    if name in ("status", "place"):
        given = f"PLACE={disc.address(STATUS if name == 'status' else PLACE):#x} HOLD=1"
    if name in ("confirm", "retry"):
        given = f"MENU_ADDR={disc.address(CONFIRM if name == 'confirm' else RETRY):#x}"
    given = given.split()
    given += [f"ERA_MENU={disc.address(ERA_MENU):#x}", f"PROMPT={disc.address(PROMPT):#x}"]
    if name == "save":
        given.append("CARD={1,1,99,59}")  # name Kasumi, era Present, 99:59
    return given


def run(disc, case):
    name, scene, frames, given, options = case
    if not scene.startswith("menu_"):
        frames += LATER  # the English talk before the warp's jump takes more boxes than the marker disc's
        options = ""
        given = " ".join(f"SECOND={int(v[7:]) + LATER}" if v.startswith("SECOND=") else v for v in given.split())
    folder = QA / name
    args = ["--out", folder, "--frames", str(frames), "--debugger", "--script", "tools/debug/warp.lua",
            "--script", "tools/probes/boxes.lua", "--var", f"SCENE='{scene}'"]
    if not scene.startswith("menu_"):
        args += ["--var", f"EXPECT_SIZE={disc.script(scene.upper()).size}"]
    for var in variables(disc, name, given):
        args += ["--var", var]
    (folder / "log.txt").unlink(missing_ok=True)
    marker_check.skill("emu.py", "build/exodus_en.cue", *args, *options.split())
    log = (folder / "log.txt").read_text("utf8")
    expected = [disc.printed(what) for what in SHOWN[name]] + LOGGED.get(name, [])
    if name == "save":
        expected.append("card title " + TITLE.encode("cp932").hex())
    missing = [token for token in expected if token not in log]
    if missing:
        raise SystemExit(f"{name}: the screen never printed {missing}, see {folder}/log.txt")
    print(f"{name}: shows {len(expected)} expected texts")


if __name__ == "__main__":
    cases = marker_check.CASES + EXTRA
    if sys.argv[1:]:
        cases = [c for c in cases if c[0] in sys.argv[1:]]
    disc = Disc()
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(lambda case: run(disc, case), cases))
