"""Run read-only reviews with the project's review agent, a few at a time.

Usage (repo root):
  python -X utf8 tools/review.py batch p01 p02 ..     work/review/<p>.txt -> work/review/<p>.report.md
  python -X utf8 tools/review.py story CHAPTER ..      work/qa/story/chapters/<c>.txt -> work/qa/story/reports/<c>.md
Options: --jobs N (default 4), --spec agent[:model[:effort]] (default codex, docs/decisions.md D8).
A review that already has a report is skipped; delete the report to run it again.
"""
import argparse
import concurrent.futures
import pathlib
import subprocess
import sys
import time

from skill import SKILL

ROOT = pathlib.Path(__file__).resolve().parent.parent
KINDS = {
    "batch": ("docs/reviewer-brief.md", "pairs file", "work/review/{}.txt", "work/review/{}.report.md"),
    "story": ("docs/story-reviewer-brief.md", "chapter file", "work/qa/story/chapters/{}.txt", "work/qa/story/reports/{}.md"),
}


def run(kind, name, spec):
    brief, what, source, report = KINDS[kind]
    source, report = source.format(name), ROOT / report.format(name)
    if report.exists() and report.stat().st_size:
        return name, 0, "already done"
    if not (ROOT / source).exists():
        return name, 1, f"no {source}"
    report.parent.mkdir(parents=True, exist_ok=True)
    prompt = (f"Read {brief} in this repository and follow it for the {what} {source}. "
              "Read the whole file. Your final message is the report itself, nothing else.")
    start = time.time()
    done = subprocess.run([sys.executable, "-X", "utf8", str(pathlib.Path(SKILL) / "scripts/review_agent.py"), spec,
                           "--out", str(report)], input=prompt, text=True, encoding="utf-8", cwd=ROOT, capture_output=True)
    return name, done.returncode, f"{time.time() - start:.0f} s {done.stderr[-300:] if done.returncode else ''}"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("kind", choices=KINDS)
    parser.add_argument("names", nargs="+")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--spec", default="codex")
    args = parser.parse_args()
    failed = 0
    with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
        for task in concurrent.futures.as_completed([pool.submit(run, args.kind, n, args.spec) for n in args.names]):
            name, code, note = task.result()
            failed |= code
            print(name, "FAILED" if code else "ok", note, flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
