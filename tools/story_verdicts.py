"""Write the story-pass verdicts from the reports, for the text as it is now.

Usage (repo root): python -X utf8 tools/story_verdicts.py [CHAPTER ..]   default: every chapter
Rebuilds the chapter files and the manifest first. A verdict passes (`ok`) only when the chapter's report was written about
exactly this text (the hash tools/review.py puts in it), is a finished review of all of it (review.fault()) and has no Critical
or Important finding that docs/review-waived.tsv doesn't rule out: that row is the only way past an `issue`. A chapter edited since, for a finding or for anything else, is an `issue` until tools/review.py has had it
read again. Exit 1 while any chapter is one. tools/translate_check.py runs this, so no old verdict can stand in for a review.
"""
import pathlib
import subprocess
import sys

import review
import review_fixes
from skill import SKILL

STORY = pathlib.Path(__file__).resolve().parent.parent / "work/qa/story"
GATE = str(pathlib.Path(SKILL) / "scripts/qa_gate.py")


def judge(chapter, report, rows):
    """(verdict, note, open issues) for one chapter file and its report."""
    if report.exists() and not review.current(chapter, report):
        return "issue", "changed since its review", ["run tools/review.py story"]
    if why := review.fault("story", chapter, report):
        return "issue", "no finished review", [why, "run tools/review.py story"]
    found = review_fixes.blocking(report)
    left = [f"{severity} {key or 'unreadable'}: {note}" for severity, key, note, _, _ in found
            if not review_fixes.reason(key, note, rows)]
    if left:
        return "issue", f"{len(left)} open", left
    return "ok", f"{len(found)} Critical/Important ruled out" if found else "no Critical/Important", []


def main(names):
    for command in (["tools/batches.py", "chapters"],
                    [GATE, "init", "work/qa/story/manifest.tsv", "work/qa/story/chapters", "--glob", "*.txt"]):
        subprocess.run([sys.executable, "-X", "utf8", *command], cwd=STORY.parents[2], check=True, stdout=subprocess.DEVNULL)
    rows, failed, bad = review_fixes.waived(), 0, []
    (STORY / "verdicts").mkdir(exist_ok=True)
    for name in names or sorted(p.stem for p in (STORY / "chapters").glob("*.txt")):
        chapter = STORY / "chapters" / f"{name}.txt"
        verdict, note, left = judge(chapter, STORY / "reports" / f"{name}.md", rows)
        # The gate dates a verdict file by its content, so the text's hash keeps an unchanged "ok" from looking older than its chapter.
        text = review.digest(chapter)[:10]
        (STORY / "verdicts" / f"{name}.tsv").write_text(f"{name}\t{verdict}\t{note} (text {text})\n", encoding="utf-8", newline="\n")
        if left:
            failed += 1
            bad += [f"{verdict} {name} {note}", *(f"    {line}" for line in left)]
        else:
            print(verdict, name, note)
    print("\n".join([*bad, f"story: {failed} chapters without a passing review"]))  # last, where translate_check.py's excerpt shows them
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
