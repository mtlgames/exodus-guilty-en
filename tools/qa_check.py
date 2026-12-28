"""Phase 8's check (docs/status.json): exit 0 only when the built English disc was toured, reviewed and is clean.

Usage (repo root, after tools/build.py): python -X utf8 tools/qa_check.py
Runs side by side:
- smoke: a cold boot to the title menu;
- tours: every step of tools/qa_tour.py passed on exactly this disc (work/qa/passed.json);
- sheets: every contact sheet has a reviewer's verdict with no open issue, and docs/polish.md is ticked;
- coverage: every string was shown in the game or is listed with its reason in docs/text_unshown.tsv;
- centred: the choice boxes and centred menus are centred to 2 pixels (tools/centred.py).
"""
import concurrent.futures
import subprocess
import sys

import cdimg
import qa_tour
from skill import SKILL

ROOT = cdimg.ROOT
STEPS = {
    "smoke": ["tools/skillrun.py", "emu.py", "build/exodus_en.cue", "--out", "work/qa/smoke", "--route",
              "tools/routes/boot.txt", "--smoke"],
    "sheets": [f"{SKILL}/scripts/qa_gate.py", "check", "work/qa/manifest.tsv", "work/qa/verdicts", "--polish", "docs/polish.md"],
    "coverage": [f"{SKILL}/scripts/textcover.py", "work/qa/cover", "work/qa/cover/strings.tsv", "--waive", "docs/text_unshown.tsv"],
    "centred": ["tools/centred.py"],
}


def run(command):
    done = subprocess.run([sys.executable, "-X", "utf8", *command], cwd=ROOT, text=True, encoding="utf-8",
                          errors="replace", stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return done.returncode, done.stdout.strip().splitlines()


def main():
    disc, passed = qa_tour.build_hash(), qa_tour.passed()
    old = [step for step in qa_tour.STEPS if passed.get(step) != disc]
    print("tours:", "FAIL, not passed on this disc: " + " ".join(old) if old else "OK")
    failed = bool(old)
    with concurrent.futures.ThreadPoolExecutor() as pool:
        jobs = {name: pool.submit(run, command) for name, command in STEPS.items()}
        for name, job in jobs.items():
            code, lines = job.result()
            failed |= bool(code)
            print(f"{name}: {'FAIL' if code else 'OK'}", *lines[-20 if code else -1:], sep="\n  ")
    print("phase 8 check:", "FAILED" if failed else "OK")
    return failed


if __name__ == "__main__":
    sys.exit(main())
