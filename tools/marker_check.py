"""Rebuild the marker disc, exercise its actual printers and run the width gate."""
from concurrent.futures import ThreadPoolExecutor
import json
import subprocess
import sys

import build
from markers import Markers, OUT, ROOT, TORTURE, encode

QA = ROOT / "work/qa/boxes"
CASES = [
    ("talk", "a020", 4960, "OP='3b023800' DEST=0xb38 ENDCODE=4344 HOLD=1 SECOND=4560 TRACE_TEXT='A020_0056'", "--shots 4460"),
    ("book", "a020", 4700, "COPY=0xad0 DEST=0xb38 ENDCODE=4344 COUNT=4 HOLD=1 TRACE_TEXT='A020_0045'", ""),
    ("choice", "a330", 4450, "COPY=0xff8 DEST=0xb38 ENDCODE=0x1130 COUNT=34 HOLD=1", ""),
    ("answer", "b010", 4470, "COPY=0x38c DEST=0x47c ENDCODE=3258 COUNT=8 HOLD=1 BOARD={13,0,24,0,100}", "--shots 4120"),
    ("reject", "b010", 4470, "COPY=0x38c DEST=0x47c ENDCODE=3258 COUNT=8 HOLD=1 BOARD={0,0,0,0,0,0,100}", "--shots 4170"),
    ("save", "menu_save", 8900, "SHOW_TITLE=1", "--shots 2990,6960,7350,7950,8370"),
    ("gear", "b050", 4520, "COPY=0xce6 DEST=0x47c ENDCODE=10064 COUNT=164 HOLD=1", ""),
    ("submenu", "b050", 4600, "COPY=0x1596 DEST=0x47c ENDCODE=10064 COUNT=162 HOLD=1 SECOND=4300", "--shots 4250"),
    ("status", "b050", 4700, "PLACE=0x80010424 HOLD=1", ""),
    ("place", "b050", 4700, "PLACE=0x80012b9c HOLD=1", ""),
    ("items", "menu_items", 7300, "ITEMS=1", ""),
    ("option", "menu_option", 2540, "", ""),
    ("inventory", "menu_items", 7300, "", ""),
    ("map", "menu_map", 7300, "", ""),
    ("log", "menu_log", 7300, "", ""),
    ("confirm", "a010", 3000, "MENU_ADDR=0x80012938", ""),
    ("retry", "a010", 3000, "MENU_ADDR=0x8001294c", ""),
]
EXPECTED = {
    "talk": ["page 150 [A020_0056]", encode(TORTURE).decode("ascii") + "X"],
    "book": ["page 240 [A020_0045]"], "choice": ["[A330_0083]"],
    "answer": ["answer 1"], "reject": ["answer 0"],
    "save": ["[3198]", "[30BC]", "[2844]", "[2590]", "[2244]", "[HA70]", "[21FC]", "[348C]"],
    "gear": ["[B050_0105]"], "submenu": ["[B050_0149]", "[B050_0152]"],
    "status": ["[31B8]"], "place": ["[339C]"], "items": ["[1844]", "[3058]"],
    "option": ["[0998]"], "inventory": ["[3094]"], "map": ["[29D4]"],
    "log": ["[A010_0057]", "[15FC]", "size 540x240"], "confirm": ["[3138]"], "retry": ["[314C]"],
    "reload": ["[2844]", "save regions 3 56 56"],
}


def skill(name, *args):
    subprocess.run([sys.executable, "-X", "utf8", "tools/skillrun.py", name, *args], cwd=ROOT, check=True)


def tour(case):
    name, scene, frames, variables, options = case
    folder = QA / name
    args = ["--out", folder, "--frames", str(frames), "--debugger", "--smoke",
            "--script", "tools/debug/warp.lua", "--script", "tools/probes/boxes.lua",
            "--var", f"SCENE='{scene}'"]
    sizes = json.loads((OUT / "sizes.json").read_text("ascii"))
    if scene in sizes:
        args.extend(["--var", f"EXPECT_SIZE={sizes[scene]}"])
    for var in variables.split():
        args.extend(["--var", var])
    skill("emu.py", "build/exodus_en.cue", *args, *options.split())
    log = (folder / "log.txt").read_text("utf8")
    expected = EXPECTED[name].copy()
    if name not in ("confirm", "retry"):
        expected.append("REACHED " + scene)
    for token in expected:
        if token not in log:
            raise ValueError(f"{name}: missing {token!r} in {folder}/log.txt")
    for problem in ["pool exhausted", "slots exhausted", "STACK UNDER FLOW"]:
        if problem in log:
            raise ValueError(f"{name}: {problem}")


def run():
    skill("emu.py", "build/exodus_en.cue", "--out", QA / "smoke", "--route", "tools/routes/boot.txt", "--smoke")
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(tour, CASES))
    card = QA / "save/memcard1.mcd"
    title = card.read_bytes()[8196:8256]
    if not title.startswith(b"[2244]") or b"[348C]" not in title:
        raise ValueError("wrong card title")
    tour(("reload", "menu_save", 8800, "", "--sav work/qa/boxes/save/memcard1.mcd --shots 7800"))
    skill("boxes.py", OUT / "text.tsv", "docs/boxes.tsv")


if __name__ == "__main__":
    build.build(Markers())
    run()
