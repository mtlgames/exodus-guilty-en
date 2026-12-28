"""The marker tour's screens (tools/marker_check.py) on the English disc, to look at: work/qa/screens/<name>/.

Usage (repo root, after tools/build.py): python -X utf8 tools/screens.py [NAME ..]
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor

import marker_check
import scjm
import sdlz
import cdimg

QA = marker_check.ROOT / "work/qa/screens"
LATER = 3000
# The password board with the English cells: L, A, V, A (tools/markers.py CELLS), then confirm (cell 100 = start).
EXTRA = [("reload", "menu_save", 8800, "", "--sav work/qa/screens/save/memcard1.mcd --shots 7800")]


def run(case):
    name, scene, frames, variables, options = case
    if not scene.startswith("menu_"):
        frames += LATER  # the English talk before the warp's jump takes more boxes than the marker disc's
        options = ""
    args = ["--out", QA / name, "--frames", str(frames), "--debugger", "--script", "tools/debug/warp.lua",
            "--script", "tools/probes/boxes.lua", "--var", f"SCENE='{scene}'"]
    if scene in SIZES:
        args += ["--var", f"EXPECT_SIZE={SIZES[scene]}"]
    for var in variables.split():
        args += ["--var", var]
    marker_check.skill("emu.py", "build/exodus_en.cue", *args, *options.split())


def sizes(names):
    """Decompressed size of each script on the English disc: warp.lua proves the load with it."""
    tree = marker_check.ROOT / "work/qa/disc"
    exe = (tree / cdimg.EXE.name).read_bytes()
    found = {n[:-4].lower(): (s, z) for _, n, s, z in cdimg.entries(exe) if n.endswith(".SBN")}
    out = {}
    with (tree / cdimg.IMG.name).open("rb") as img:
        for name in names:
            sector, size = found[name]
            img.seek(sector * cdimg.SECTOR)
            out[name] = scjm.Script(sdlz.decompress(img.read(size))).size
    return out


if __name__ == "__main__":
    import build
    import tempfile
    cases = marker_check.CASES + EXTRA
    if sys.argv[1:]:
        cases = [c for c in cases if c[0] in sys.argv[1:]]
    tree = marker_check.ROOT / "work/qa/disc"
    with tempfile.TemporaryDirectory(dir=marker_check.ROOT / "work", prefix="screens-") as folder:
        build.run_tool(folder, "dumpsxiso", "-x", tree, "-s", "layout.xml", build.OUTPUT.with_suffix(".cue"))
    SIZES = sizes({c[1] for c in cases if not c[1].startswith("menu_")})
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(run, cases))
