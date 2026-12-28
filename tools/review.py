"""Run read-only reviews with the project's review agent, a few at a time.

Usage (repo root):
  python -X utf8 tools/review.py batch p01 p02 ..     work/review/<p>.txt -> work/review/<p>.report.md
  python -X utf8 tools/review.py story [CHAPTER ..]    work/qa/story/chapters/<c>.txt -> work/qa/story/reports/<c>.md
                                                       (default: every chapter; run `tools/batches.py chapters` first)
Options: --jobs N (default 4), --spec agent[:model[:effort]] (default codex, docs/decisions.md D8).
The first line of a report is the hash of the file the reviewer read. A review is skipped only while its report has the hash
of the file as it is now and is a finished one (fault()); else the old report moves to an `archive` folder beside it (its Minor
findings stay in tools/polish.py's reach) and the review runs again. An unfinished answer is never kept as a report: it stays
in `<report>.draft` to look at, and the next run asks again.
"""
import argparse
import concurrent.futures
import hashlib
import pathlib
import re
import subprocess
import sys
import time

import review_fixes
from skill import SKILL

ROOT = pathlib.Path(__file__).resolve().parent.parent
KINDS = {
    "batch": ("docs/reviewer-brief.md", "pairs file", "work/review/{}.txt", "work/review/{}.report.md"),
    "story": ("docs/story-reviewer-brief.md", "chapter file", "work/qa/story/chapters/{}.txt", "work/qa/story/reports/{}.md"),
}
STAMP = re.compile(r"<!-- read \S+ sha1 (\w{40}) -->\n")
END = re.compile(r"^## END - (\d+) entries", re.M)
ASSESSMENT = re.compile(r"^#+[ \t]*Assessment\b.*\n", re.M)
SAID = re.compile(r"[\s`*]*(ok|approved|issue|needs fixes)\b[\s`*]*[-–—.:]*\s*(.*)", re.I)  # as the skill's qa_gate.py verdict reads it


def digest(path):
    return hashlib.sha1(path.read_bytes()).hexdigest()


def read_hash(report):
    """The hash of the file a report's reviewer read; None without a report, or for one from before the stamps."""
    found = STAMP.match(report.read_text(encoding="utf-8")) if report.exists() else None
    return found and found[1]


def current(source, report):
    """The report's reviewer read this very text."""
    return source.exists() and read_hash(report) == digest(source)


def fault(kind, source, report):
    """Why the report is not a finished review of the whole source file, or "" if it is one. A story report must open its one
    Assessment with `ok` or `issue` and "all N entries" (docs/story-reviewer-brief.md), and an `issue` must list what it is:
    anything else is a reviewer who stopped early or said nothing usable, not a verdict."""
    if not report.exists():
        return "no report"
    parts = ASSESSMENT.split(report.read_text(encoding="utf-8"))
    said = SAID.match(parts[1]) if len(parts) == 2 else None
    if not said:
        return "no single Assessment that starts with its outcome"
    entries = END.findall(source.read_text(encoding="utf-8"))[-1]
    if kind == "batch":
        return "" if entries in re.findall(r"\d+", "".join(parts)) else f"doesn't say it read all {entries} entries"
    if not re.match(rf"all {entries} entries\b", said[2], re.I):
        return f'Assessment doesn\'t start with "all {entries} entries": {said[0].strip()[:120]}'
    if said[1].lower() not in ("ok", "approved") and not review_fixes.blocking(report):
        return f"an issue, but no Critical or Important finding: {said[2][:120]}"
    return ""


def archive(report):
    if report.exists():
        folder = report.parent / "archive"
        folder.mkdir(exist_ok=True)
        # named by its own content: the reports from before the stamps have no hash of what they read
        report.replace(folder / f"{report.stem}.{digest(report)[:10]}.md")


def shown(path):
    """{id: English} of a pairs or chapter file."""
    lines = path.read_text(encoding="utf-8").splitlines()
    return {m[1]: after.strip() for line, after in zip(lines, lines[1:]) if (m := re.match(r">> (\S+) \|", line))}


def edited(source):
    """Entries whose English is no longer what the line review (work/review/p*.txt) saw."""
    seen = {}
    for pairs in sorted((ROOT / "work/review").glob("p*.txt")):
        seen.update(shown(pairs))
    return [key for key, english in shown(source).items() if seen.get(key) != english]


def run(kind, name, spec):
    brief, what, source, report = KINDS[kind]
    source, report = ROOT / source.format(name), ROOT / report.format(name)
    if not source.exists():
        return name, 1, f"no {source}"
    if current(source, report) and not fault(kind, source, report):
        return name, 0, "already done for this text"
    where = source.relative_to(ROOT).as_posix()
    prompt = (f"Read {brief} in this repository and follow it for the {what} {where}. "
              "Read the whole file. Your final message is the report itself, nothing else.")
    if kind == "story" and (keys := edited(source)):
        prompt += ("\n\nThese entries were edited after their line-by-line review. For them also check every page against the "
                   f"Japanese (meaning, speaker, omissions): {' '.join(keys)}")
    before = digest(source)
    draft = report.with_name(report.name + ".draft")
    report.parent.mkdir(parents=True, exist_ok=True)
    start = time.time()
    done = subprocess.run([sys.executable, "-X", "utf8", str(pathlib.Path(SKILL) / "scripts/review_agent.py"), spec,
                           "--out", str(draft)], input=prompt, text=True, encoding="utf-8", cwd=ROOT, capture_output=True)
    took = f"{time.time() - start:.0f} s"
    if done.returncode:
        return name, 1, f"{took} {done.stderr[-300:]}"
    if digest(source) != before:
        return name, 1, f"{took} {where} changed during the review: run it again"
    if why := fault(kind, source, draft):
        return name, 1, f"{took} unfinished, run it again: {why} ({draft})"
    archive(report)
    report.write_text(f"<!-- read {where} sha1 {before} -->\n{draft.read_text(encoding='utf-8')}", encoding="utf-8", newline="\n")
    draft.unlink()
    return name, 0, took


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("kind", choices=KINDS)
    parser.add_argument("names", nargs="*")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--spec", default="codex")
    args = parser.parse_args()
    if not args.names and args.kind == "story":
        args.names = sorted(p.stem for p in (ROOT / "work/qa/story/chapters").glob("*.txt"))
    failed = 0
    with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
        for task in concurrent.futures.as_completed([pool.submit(run, args.kind, n, args.spec) for n in args.names]):
            name, code, note = task.result()
            failed |= code
            print(name, "FAILED" if code else "ok", note, flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
