"""Phase 6's check (docs/status.json): exit 0 only when the translation is complete, reviewed and drawn.

Usage (repo root): python -X utf8 tools/translate_check.py
Runs side by side: batches.py lint (every line has checked English), consistency.py (repeated lines match), review_fixes.py
--open (no Critical/Important left), polish.py --check (every Minor finding recorded in docs/polish.md; closing them is phase 7),
the story pass (story_verdicts.py: chapter files rebuilt from script/, and a report counts only for the very text its reviewer
read), and gfx.py --check (graphics text and movie captions).
"""
import concurrent.futures
import subprocess
import sys
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parent.parent
GATE, STORY = str(Path(SKILL) / "scripts/qa_gate.py"), "work/qa/story/"
STEPS = {
    "lint": [["tools/batches.py", "lint"]],
    "consistency": [["tools/consistency.py"]],
    "reviews": [["tools/review_fixes.py", "--open"]],
    "minor findings": [["tools/polish.py", "--check"]],
    "story pass": [["tools/story_verdicts.py"], [GATE, "check", STORY + "manifest.tsv", STORY + "verdicts"]],
    "graphics": [["tools/gfx.py", "--check"]],
}


def run(commands):
    out = ""
    for command in commands:
        done = subprocess.run([sys.executable, "-X", "utf8", *command], cwd=ROOT, text=True, encoding="utf-8",
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        out = done.stdout.strip()
        if done.returncode:
            break
    return done.returncode, out.splitlines()


def main():
    failed = 0
    with concurrent.futures.ThreadPoolExecutor() as pool:
        for name, (code, out) in zip(STEPS, pool.map(run, STEPS.values())):
            print(f"{'FAIL' if code else 'ok  '} {name}: {out[-1] if out else ''}")
            if code:
                failed = 1
                print("\n".join(f"     {line[:300]}" for line in out[-15:-1]))
    return failed


if __name__ == "__main__":
    sys.exit(main())
