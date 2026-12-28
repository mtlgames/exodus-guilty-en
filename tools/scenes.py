"""Warp to every scene of tools/debug/scenes.tsv on the English disc and shoot its first message: no savestates kept.

Usage (repo root, after tools/build.py): python -X utf8 tools/scenes.py [SCENE ..] [--force]
Runs: work/qa/scenes/<scene>/. Sheets: work/qa/sheets/scene/scene_<nn>.png, 12 whole screens each in scenes.tsv order.
A scene is skipped when nothing its opening is made of changed since it passed (key).Exit 1 when a scene was not reached, is blank or ran out of sprites.
"""
import hashlib
import re
import shutil
import subprocess
import sys

import numpy
from PIL import Image

import cdimg
import insert
import screens
import viewer
from skill import SCRIPTS, SKILL

ROOT = cdimg.ROOT
RUNS, SHEETS = ROOT / "work/qa/scenes", ROOT / "work/qa/sheets/scene"
PER = 12


def names():
    rows = (ROOT / "tools/debug/scenes.tsv").read_text("utf8").splitlines()
    return [r.split("\t")[0] for r in rows if r.strip() and not r.startswith("#")]


def key(scene):
    """What this scene's opening is made of: the program, its text, the text the warp plays first, the pictures, the tools."""
    h = hashlib.sha1(viewer.program())
    scripts = [ROOT / f"script/{n}.json" for n in ("A_START", "A010", scene.upper())]
    tools = [ROOT / n for n in ("tools/debug/warp.lua", "tools/probes/boxes.lua", "tools/scenes.py")]
    for path in [*scripts, *tools, *sorted(p for p in (ROOT / "gfx").rglob("*") if p.is_file())]:
        if path.exists():
            h.update(path.read_bytes())
    return h.hexdigest()


def shoot(scene, stamp):
    folder = RUNS / scene
    done = folder / "done"
    if done.exists() and done.read_text() == stamp:
        return 0
    if folder.exists():
        shutil.rmtree(folder)  # this script's own earlier run
    folder.mkdir(parents=True)
    command = [sys.executable, "-X", "utf8", f"{SKILL}/scripts/emu.py", "build/exodus_en.cue", "--out", str(folder), "--debugger",
               "--frames", "12000", "--script", "tools/debug/warp.lua", "--script", "tools/probes/boxes.lua",
               "--var", f"SCENE='{scene}'", "--var", "ANY_SIZE=true"]
    with (folder / "emu.log").open("wb") as log:
        code = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT).returncode
    text = (folder / "log.txt").read_text("utf8", "replace") if (folder / "log.txt").exists() else ""
    shot = folder / "final.png"
    problem = (f"emulator exit {code}" if code else "not reached" if f"REACHED {scene} " not in text else
               "the sprites ran out" if "sprite pool exhausted" in text else
               "blank" if not shot.exists() or numpy.asarray(Image.open(shot).convert("L")).std() < 4 else "")
    if problem:
        print(f"{scene}: {problem}", flush=True)
        return 1
    cover(scene, text)
    done.write_text(stamp)
    return 0


def cover(scene, text):
    """textcover.py's lines for the place labels the scene's own script drew."""
    if not (ROOT / f"script/{scene.upper()}.json").exists():
        return
    drawn = set(re.findall(r"^\d+ print [0-9a-f]+ [0-9a-f]+ (.*) at \d+,\d+ size .* font 1$", text, re.M))
    numbers = viewer.numbers()
    folder = ROOT / "work/qa/cover" / f"scene-{scene}"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "log.txt").write_text("".join(
        f"TEXT {numbers[r['id']]:x}\n" for r in insert.read(scene.upper())
        if r.get("box") == "location" and r["id"] in numbers and r["en"].strip() in {d.strip() for d in drawn}), encoding="ascii")


def main(argv):
    sys.path.append(SCRIPTS)
    from pool import run_pool
    every = names()
    wanted = [a for a in argv if not a.startswith("--")] or every
    if "--force" in argv:
        for n in wanted:
            (RUNS / n / "done").unlink(missing_ok=True)
    screens.Disc()  # unpack the built disc when it is new
    results = run_pool(wanted, lambda n: shoot(n, key(n)), workers=6, retries=1)
    failed = [n for n, r in results.items() if r != "ok"]
    SHEETS.mkdir(parents=True, exist_ok=True)
    for old in SHEETS.glob("scene_*.png"):
        old.unlink()
    ready = [n for n in every if (RUNS / n / "final.png").exists()]
    for i in range(0, len(ready), PER):
        page = Image.new("RGB", (3 * 644, 4 * 484), (255, 0, 255))
        for k, n in enumerate(ready[i:i + PER]):
            with Image.open(RUNS / n / "final.png") as im:
                page.paste(im.convert("RGB").resize((640, 480), Image.NEAREST), (k % 3 * 644, k // 3 * 484))
        page.save(SHEETS / f"scene_{i // PER + 1:02d}.png")
    print(f"{len(wanted)} scenes, {len(failed)} failed", *failed)
    return bool(failed)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
