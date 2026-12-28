"""Regenerate every scene state with a proof shot, then boot the edited saves (phase 2 check).

Usage (repo root): python -X utf8 tools/debug/regen.py [--rom CUE] [any scene_states.py regen flag, e.g. --resume]
States and proof shots: work/states/scenes/. Save fixtures: work/saves/ (the menu_save scene writes the base card).
"""
import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
CASES = {"case_field": None, "case_c600": "c600"}  # edited save -> the script it loads into
LOAD_ROUTE = "2100 -;6 circle;200 -;6 circle;200 -;6 circle;300 -;6 circle;800 -;6 circle;600 -"
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL  # noqa: E402


def main(argv):
    rom = "rom/Exodus Guilty (Japan).cue"
    if "--rom" in argv:
        i = argv.index("--rom")
        rom = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/debug/gen_scenes.py")], cwd=ROOT, check=True)
    regen = [sys.executable, "-X", "utf8", f"{SKILL}/scripts/scene_states.py", "regen", "tools/debug/scenes.tsv",
             "--rom", rom, "--warp", "tools/debug/warp.lua", "--out", "work/states/scenes", "--debugger",
             "--frames", "12000", "--jobs", "8", *argv]
    if code := subprocess.run(regen, cwd=ROOT).returncode:
        return code
    saves = ROOT / "work/saves"
    saves.mkdir(parents=True, exist_ok=True)
    base = saves / "base.mcd"
    shutil.copy(ROOT / "work/states/scenes/_run/menu_save/memcard1.mcd", base)
    for name, script in CASES.items():
        subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/debug/save.py"), str(base),
                        str(saves / f"{name}.mcd"), *(["--script", script] if script else [])], cwd=ROOT, check=True)
    # --resume: the scenes above are proven, only the saves boot. The flag is the "S" of the loaded script's header.
    return subprocess.run([*regen, "--resume", "--sav-cases", "work/saves/case_*.mcd", "--sav-route", LOAD_ROUTE,
                           "--sav-flag", "801EA7BC=53"], cwd=ROOT).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
