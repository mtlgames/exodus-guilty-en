"""Write the story-pass verdicts from the reports, after the fixes are in script/.

Usage (repo root): python -X utf8 tools/story_verdicts.py [CHAPTER ..]   default: every report in work/qa/story/reports/
Rebuilds the chapter files and the manifest first, so the verdicts count for the text as it is now. A chapter gets `ok` when its
report has no Critical or Important issue, `fixed` when none of them still has its old wording (or it is ruled out in
docs/review-waived.tsv), and otherwise `issue`, with the open ones printed. Exit 1 if a report is missing, unfinished or open.
Only run it when the reports cover the text: after later rewrites, reread the changed lines first.
"""
import hashlib
import pathlib
import re
import subprocess
import sys

import batches
import review_fixes
from skill import SKILL

STORY = pathlib.Path(__file__).resolve().parent.parent / "work/qa/story"
GATE = str(pathlib.Path(SKILL) / "scripts/qa_gate.py")


def judge(report, english, rows):
    """(verdict, note, open issues) for one report file."""
    text = report.read_text(encoding="utf-8") if report.exists() else ""
    if not re.search(r"^#+\s*Assessment", text, re.M):
        return "issue", "no finished report", ["no finished report"]
    serious = [i for i in review_fixes.issues(report) if i[0] in ("Critical", "Important")]
    left = [f"{severity} {key}: {note}" for severity, key, note, old, _ in serious
            if (old is None or old in english.get(key, "")) and not review_fixes.reason(key, note, rows)]
    if left:
        return "issue", f"{len(left)} open", left
    return ("fixed", f"{len(serious)} Critical/Important fixed or ruled", []) if serious else ("ok", "no Critical/Important", [])


def main(names):
    for command in (["tools/batches.py", "chapters"],
                    [GATE, "init", "work/qa/story/manifest.tsv", "work/qa/story/chapters", "--glob", "*.txt"]):
        subprocess.run([sys.executable, "-X", "utf8", *command], cwd=STORY.parents[2], check=True, stdout=subprocess.DEVNULL)
    english = {batches.entry_key(e): e.get("en") or "" for _, _, es in batches.docs() for e in es}
    rows, failed = review_fixes.waived(), 0
    (STORY / "verdicts").mkdir(exist_ok=True)
    for name in names or sorted(p.stem for p in (STORY / "chapters").glob("*.txt")):
        verdict, note, left = judge(STORY / "reports" / f"{name}.md", english, rows)
        # The gate dates a verdict file by its content, so the text's hash keeps an unchanged "ok" from looking older than its chapter.
        text = hashlib.sha1((STORY / "chapters" / f"{name}.txt").read_bytes()).hexdigest()[:10]
        (STORY / "verdicts" / f"{name}.tsv").write_text(f"{name}\t{verdict}\t{note} (text {text})\n", encoding="utf-8", newline="\n")
        print(verdict, name, note)
        for line in left:
            print("   ", line)
        failed |= bool(left)
    return failed


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
