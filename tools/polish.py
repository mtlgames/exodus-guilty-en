"""docs/polish.md: every Minor finding of every review, each open until it is fixed or ruled out with a reason.

Usage (repo root):
  python -X utf8 tools/polish.py           add the findings that aren't listed yet, and tick the open ones fixed as suggested
  python -X utf8 tools/polish.py --check   exit 1 if a review has a Minor finding that isn't listed, or a ticked line says no reason
  python -X utf8 tools/polish.py --open    the same, and exit 1 while a line is open (phase 7's gate)
Reads the line reviews (work/review/p*.report.md) and the story reviews, replaced ones too (work/qa/story/reports/**).
A line is `- [ ] ids - gist - problem - "old" => "new" (report)`. To close one by hand: `- [x]`, and ` | fixed: how` or
` | waived: why` at the end. Lines may also be added by hand; keep their ids in front.
"""
import pathlib
import re
import sys

import review_fixes

ROOT = pathlib.Path(__file__).resolve().parent.parent
POLISH = ROOT / "docs/polish.md"
LINE = re.compile(r"- \[([ x])\] (.*?)(?: \| ((?:fixed|waived).*))?$")
HEAD = """# Polish checklist

The Minor findings of all reviews, kept by `tools/polish.py` (its docstring has the format). Phase 7 closes every open line.

## Findings"""


def reports():
    """(name for the checklist, path), oldest kind first."""
    for path in sorted((ROOT / "work/review").glob("p*.report.md")):
        yield path.name.split(".")[0], path
    for path in sorted((ROOT / "work/qa/story/reports").glob("**/*.md")):
        yield "story " + path.name.split("_")[0], path


def fixed(keys, old, new, texts):
    """The suggested wording is in every entry named, and the old one is gone."""
    return bool(new) and all(new in texts.get(k, "") and (old in new or old not in texts.get(k, "")) for k in keys)


def collect(found, lines, texts):
    """The checklist lines with new findings added and those fixed as suggested ticked. found: (report name, finding)."""
    lines, at = list(lines), {}
    for n, line in enumerate(lines):
        if m := LINE.match(line):
            at[m[2]] = n
    for name, (severity, keys, note, old, new) in found:
        if severity != "Minor":
            continue
        text = f"{', '.join(keys) or 'UNREADABLE'} - {note} ({name})"
        done = keys and fixed(keys, old, new, texts)
        if text not in at:
            at[text] = len(lines)
            lines.append(f"- [ ] {text}")
        if done and lines[at[text]].startswith("- [ ]"):
            lines[at[text]] = f"- [x] {text} | fixed"
    return lines


def main(argv):
    old = POLISH.read_text(encoding="utf-8") if POLISH.exists() else HEAD
    found = [(name, f) for name, path in reports() for f in review_fixes.findings(path)]
    if not argv:
        POLISH.write_text("\n".join(collect(found, old.rstrip("\n").split("\n"), review_fixes.texts())).rstrip("\n") + "\n",
                          encoding="utf-8", newline="\n")
        old = POLISH.read_text(encoding="utf-8")
    rows = [m for line in old.splitlines() if (m := LINE.match(line))]
    listed = {m[2] for m in rows}
    bad = [f"not in docs/polish.md: {line}" for line in collect(found, [], {}) if LINE.match(line)[2] not in listed]
    bad += [f"ticked without a reason: {m[2]}" for m in rows if m[1] == "x" and not m[3]]
    still = [m[2] for m in rows if m[1] == " "]
    print("\n".join(bad + (still if argv != ["--check"] else [])))
    print(f"polish: {len(rows)} findings, {len(still)} open, {len(bad)} not recorded")
    return 1 if bad or still and argv == ["--open"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
