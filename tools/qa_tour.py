"""Phase 8 tours on the built English disc: everything the player can see, as sheets for the visual-QA gate.

Usage (repo root, after tools/build.py): python -X utf8 tools/qa_tour.py [STEP ..]      (default: all steps)
Steps: viewer (every dialogue, book and choice, checked pixel by pixel), pictures (cards, credits, labels, items,
puzzles, menus), stress (save screens), screens (menus, prompts), movies (captions), scenes (a warp to every scene).
What did not change since its last run is skipped where the tool can tell. Afterwards the sheets under work/qa/sheets/
enter work/qa/manifest.tsv. Then review them:
    python -X utf8 tools/skillrun.py qa_gate.py todo work/qa/manifest.tsv work/qa/verdicts --out-dir work/qa/chunks
    python -X utf8 tools/skillrun.py vqa.py codex work/qa/chunks/chunk_<round>_*.txt --verdicts work/qa/verdicts ^
        --brief docs/visual-qa-brief.md --glossary glossary.md
"""
import hashlib
import json
import re
import shutil
import subprocess
import sys

import build
import cdimg
import insert
import pictures
import screens

ROOT = cdimg.ROOT
STEPS = {"viewer": ["tools/viewer.py"], "pictures": ["tools/pictures.py"], "stress": ["tools/stress.py"],
         "screens": ["tools/screens.py"], "movies": ["tools/debug/movies.py"], "scenes": ["tools/scenes.py"]}
PASSED = ROOT / "work/qa/passed.json"
INIT = ["tools/skillrun.py", "qa_gate.py", "init", "work/qa/manifest.tsv", "work/qa/sheets", "--glob", "*.png",
        "--build", "build/exodus_en.bin"]


def build_hash():
    with build.OUTPUT.open("rb") as disc:
        return hashlib.file_digest(disc, "sha1").hexdigest()


def run(*args):
    print(">", *args, flush=True)
    return subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT).returncode


def menus():
    """Sheets and coverage lines from the last tools/screens.py run."""
    disc = screens.Disc()
    out = ROOT / "work/qa/sheets/menu"
    if out.exists():
        shutil.rmtree(out)  # this function's own sheets
    out.mkdir(parents=True)
    lists = {r["offset"]: [x.strip() for x in r["en"].split("{lf}") if x.strip()] for r in insert.read("EXE")
             if r.get("en") and "{lf}" in r["en"] and r["box"].endswith("menu") or r["id"] == "EXE_02844"}
    for folder in sorted(p for p in screens.QA.iterdir() if (p / "log.txt").exists()):
        text = (folder / "log.txt").read_text("utf8", "replace")
        printed = re.findall(r"^\d+ print ([0-9a-f]+) [0-9a-f]+ (.*) at \d+,\d+ size", text, re.M)
        rows = {t.strip() for _, t in printed}
        offsets = {o for o, lines in lists.items() if all(x in rows for x in lines)}
        offsets |= {o for name in [folder.name] for o in screens.SHOWN.get(name, []) + screens.PROVEN.get(name, [])
                    if isinstance(o, int)}
        cover = ROOT / "work/qa/cover" / f"menu-{folder.name}"
        cover.mkdir(parents=True, exist_ok=True)
        lines = pictures.text_lines(disc, {int(a, 16) for a, _ in printed}, offsets)
        (cover / "log.txt").write_text("\n".join(lines) + "\n", encoding="ascii")
        shots = sorted(folder.glob("f0*.png")) + [folder / "final.png"]
        for i in range(0, len(shots), 8):
            pictures.sheet(shots[i:i + 8], None, out / f"{folder.name}_{i // 8 + 1:02d}.png", 2)


def passed():
    """{step: SHA-1 of the disc it last passed on}."""
    return json.loads(PASSED.read_text("ascii")) if PASSED.exists() else {}


def main(argv):
    failed = []
    for step in argv or STEPS:
        disc = build_hash()
        if run(*STEPS[step]) or disc != build_hash():
            failed.append(step)
        else:
            PASSED.write_text(json.dumps(passed() | {step: disc}, indent=1), encoding="ascii")
    if not argv or "screens" in argv:
        menus()
    if failed:
        print("FAILED:", *failed)
        return 1
    return run(*INIT)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
