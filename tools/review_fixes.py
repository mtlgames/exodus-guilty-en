"""Turn review reports into a fix list for tools/repl.py, and list the issues still open.

Usage (repo root):
  python -X utf8 tools/review_fixes.py REPORT.md .. --out FIXES.tsv   id<TAB>old<TAB>new rows whose old phrase is in the entry
                                                                     exactly once; the rest is listed for a fix by hand
  python -X utf8 tools/review_fixes.py --open                        exit 1 while a batch has no report, or a Critical or
                                                                     Important issue still has its old wording
Reads the `id - gist - problem - "old" => "new"` lines (docs/reviewer-brief.md). Read the rows before applying them.
docs/review-waived.tsv: id<TAB>the old phrase or a part of it<TAB>reason, for issues ruled out.
"""
import argparse
import collections
import pathlib
import re
import sys

import batches

ROOT = pathlib.Path(__file__).resolve().parent.parent
WAIVED = ROOT / "docs/review-waived.tsv"
REVIEWS = ROOT / "work/review"
ISSUE = re.compile(r"^\W*([A-Z][A-Z0-9_]*_[0-9A-F]{4,5})\W* [-–—] (.*)$")
PAIR = re.compile(r'.*(?: [-–—:]|\.) `?["“](.+)["”]`? => `?["“](.*)["”]`?\s*\.?$')  # the last ` - "` or `. "` before the arrow opens the old phrase


def issues(path):
    """(severity, id, note, old, new) per reported line; old is None if there is no usable replacement."""
    severity = ""
    for line in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
        if heading := re.match(r"#+\s*(\w+)", line):
            severity = heading[1]
        elif m := ISSUE.match(line):
            pair = PAIR.search(m[2])
            yield severity, m[1], m[2], pair and pair[1], pair and pair[2]


def waived():
    if not WAIVED.exists():
        return []
    return [line.split("\t") for line in WAIVED.read_text(encoding="utf-8").splitlines() if line.strip()]


def reason(key, note, rows):
    return next((r[2] for r in rows if r[0] == key and r[1] in note), None)


def still_open():
    english = {batches.entry_key(e): e.get("en") or "" for _, _, es in batches.docs() for e in es}
    rows, bad = waived(), []
    seen = set()
    for report in sorted(REVIEWS.glob("p*.report.md")):
        if not report.stat().st_size:
            bad.append(f"{report.name}: empty")
            continue
        pairs = report.with_name(report.name.replace(".report.md", ".txt")).read_text(encoding="utf-8")
        seen |= set(re.findall(r"^(?:>>|  ) ([^ |]+) \|", pairs, re.M))
        for severity, key, note, old, _ in issues(report):
            if severity in ("Critical", "Important") and (old is None or old in english.get(key, "")) and not reason(key, note, rows):
                bad.append(f"{report.name} {severity} {key}: {note}")
    if missing := sorted(k for k, en in english.items() if en and k not in seen):
        bad.append(f"{len(missing)} entries in no review: {' '.join(missing[:20])}")
    print("\n".join(bad) or "reviews: every batch reviewed, no open Critical or Important issue")
    return 1 if bad else 0


def show(rows, entries):
    """Pages match one to one (batches.py check), so the English page's number finds the Japanese."""
    for key, old, new in rows:
        jp, en = entries[key]["jp"].split("\\c"), entries[key]["en"].split("\\c")
        at = entries[key]["en"].find(old)
        page = entries[key]["en"][:max(at, 0)].count("\\c")
        last = page + old.count("\\c")
        print(f"## {key}")
        for n in range(max(0, page - 1), min(len(en), last + 2)):
            print(f"{'>' if page <= n <= last else ' '} {jp[n] if n < len(jp) else ''}\n    {en[n]}")
        print(f"  OLD {old}\n  NEW {new}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("reports", nargs="*")
    parser.add_argument("--out")
    parser.add_argument("--show", action="store_true", help="print each row with its Japanese page, the pages around it and the English")
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()
    if args.open:
        return still_open()
    entries = {batches.entry_key(e): e for _, _, es in batches.docs() for e in es}
    skip, rows, count, current = waived(), [], collections.Counter(), {}
    for report in args.reports:
        for severity, key, note, old, new in issues(report):
            count[severity] += 1
            english = current.get(key, entries.get(key, {}).get("en") or "")
            if why := reason(key, note, skip):
                print(f"WAIVED {severity} {key}: {why}")
            elif old and english.count(old) == 1:
                rows.append((key, old, new))
                current[key] = english.replace(old, new)
            else:
                print(f"BY HAND {severity} {key} ({english.count(old) if old else 'no'} match): {note}")
    if args.show:
        show(rows, entries)
    if args.out:
        pathlib.Path(args.out).write_text("".join("\t".join(r) + "\n" for r in rows), encoding="utf-8", newline="\n")
    print(f"{dict(count)}; {len(rows)} rows")


if __name__ == "__main__":
    sys.exit(main())
