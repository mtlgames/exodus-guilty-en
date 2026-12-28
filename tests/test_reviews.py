import subprocess

import pytest

import polish
import review
import review_fixes
import story_verdicts
import translate_check

CHAPTER = ">> C080_0049 |  | 何を言ってるのかわからねぇな。\n   I got no clue what you're saying.\n## END - 1 entries\n"
CLEAN = "### Issues\n#### Critical\nNone.\n### Assessment\n`ok` - All 1 entries read.\n"
ISSUE = '#### Important\nC080_0049 - gist - flat - "I got no clue" => "Beats me"\n### Assessment\nissue - all 1 entries read.\n'


@pytest.fixture
def story(tmp_path, monkeypatch):
    """A repo with one chapter, and a reviewer that writes `story.says`."""
    monkeypatch.setattr(review, "ROOT", tmp_path)
    monkeypatch.setattr(translate_check, "ROOT", tmp_path)
    monkeypatch.setattr(story_verdicts, "STORY", tmp_path / "work/qa/story")
    chapter, report = (tmp_path / f"work/qa/story/{p}" for p in ("chapters/c.txt", "reports/c.md"))
    chapter.parent.mkdir(parents=True)
    chapter.write_text(CHAPTER, encoding="utf-8", newline="\n")

    class Story:
        says, calls, prompt = CLEAN, 0, ""

        def edit(self, old, new):
            chapter.write_text(chapter.read_text(encoding="utf-8").replace(old, new), encoding="utf-8", newline="\n")

        def review(self):
            return review.run("story", "c", "codex")

        def verdict(self, rows=()):
            return story_verdicts.judge(chapter, report, rows)[0]

    it = Story()
    it.chapter, it.report = chapter, report

    real = subprocess.run

    def agent(command, input=None, **how):
        if any("qa_gate.py" in str(c) for c in command):
            return real(command, **how)
        if "tools/story_verdicts.py" in command:
            return type("Done", (), {"returncode": story_verdicts.main([]), "stdout": ""})
        if not any("review_agent.py" in str(c) for c in command):  # the steps of the phase check this file doesn't test
            return type("Done", (), {"returncode": 0, "stdout": ""})
        it.calls, it.prompt = it.calls + 1, input
        with open(command[command.index("--out") + 1], "w", encoding="utf-8") as f:
            f.write(it.says)
        return type("Done", (), {"returncode": 0, "stderr": ""})

    monkeypatch.setattr(review.subprocess, "run", agent)
    return it


def test_an_edit_after_the_review_needs_a_new_review(story):
    assert story.review()[1] == 0 and story.verdict() == "ok"
    story.edit("got no clue what", "understand every word")
    assert story.verdict() == "issue"
    assert story.verdict() == "issue"  # asking again doesn't stamp it
    story.review()
    assert story.calls == 2 and story.verdict() == "ok"
    assert "C080_0049" in story.prompt
    assert len(list((story.report.parent / "archive").glob("c.*.md"))) == 1


def test_a_fixed_finding_needs_a_new_review_and_a_ruled_one_does_not(story):
    story.says = ISSUE
    story.review()
    assert story.verdict() == "issue"
    assert story.verdict([["C080_0049", "I got no clue", "kept"]]) == "ok"
    story.edit("I got no clue", "Beats me")
    assert story.verdict() == "issue"


def test_a_review_runs_once_per_text(story):
    story.review()
    assert "already done" in story.review()[2] and story.calls == 1


def test_a_report_without_the_hash_or_the_whole_chapter_does_not_count(story):
    story.report.parent.mkdir()
    story.report.write_text(CLEAN, encoding="utf-8")
    assert story.verdict() == "issue"
    story.says = CLEAN.replace("All 1 ", "Some ")
    assert story.review()[1] == 1 and story.verdict() == "issue"


NOT_A_REVIEW = {
    "read a part": "issue - I could only read 0 of 1 entries. Review incomplete.",
    "read a part, says ok": "ok - I read 0 of 1 entries.",
    "issue without a finding": "issue - All 1 entries read, but it feels off.",
    "another outcome": "Inconclusive - all 1 entries read.",
    "no outcome": "",
}


@pytest.mark.parametrize("said", NOT_A_REVIEW.values(), ids=NOT_A_REVIEW)
def test_the_phase_check_fails_until_a_complete_review_arrives(story, said):
    partial = f"### Issues\n#### Critical\nNone.\n#### Important\nNone.\n### Assessment\n{said}\n"
    story.says = partial
    assert story.review()[1] == 1 and not story.report.exists()
    assert translate_check.main() == 1
    # one that an older dispatcher did keep, with the right hash
    story.report.write_text(f"<!-- read c.txt sha1 {review.digest(story.chapter)} -->\n{partial}", encoding="utf-8")
    assert translate_check.main() == 1
    story.says = CLEAN
    assert story.review()[1] == 0 and story.calls == 2  # asked again though the chapter is the same
    assert translate_check.main() == 0


def report(tmp_path, *lines):
    path = tmp_path / "r.md"
    path.write_text("\n".join(("#### Minor", *lines)), encoding="utf-8")
    return list(review_fixes.findings(path))


def test_ids_of_findings(tmp_path):
    keys = [f[1] for f in report(tmp_path, 'C080_0091, C080_0101 - a - "x" => "y"', 'II_0070 / II_0075 - a - "x" => "y"',
                                 "SYS256.256 - a - b", "- `TITLE64K.64K` - a - b", "**MOV36** - a - b", "B_START_0002 (page 2) - a - b",
                                 "None.", "- None", "")]
    assert keys == [["C080_0091", "C080_0101"], ["II_0070", "II_0075"], ["SYS256.256"], ["TITLE64K.64K"], ["MOV36"], ["B_START_0002"]]


def test_an_unreadable_finding_is_never_dropped(tmp_path):
    found = report(tmp_path, "The whole chapter sounds flat.")
    assert found == [("Minor", [], "The whole chapter sounds flat.", None, None)]
    assert "UNREADABLE" in polish.collect([("p00", f) for f in found], [], {})[0]


def test_polish_lines_close_only_when_every_entry_is_fixed(tmp_path):
    found = [("p01", f) for f in report(tmp_path, 'A_0001, A_0002 - gist - "old" => "new"')]
    lines = polish.collect(found, [], {"A_0001": "new", "A_0002": "old"})
    assert lines[0].startswith("- [ ] A_0001, A_0002 - ")
    lines = polish.collect(found, lines, {"A_0001": "new", "A_0002": "new"})
    assert len(lines) == 1 and lines[0].startswith("- [x] ") and lines[0].endswith("(p01) | fixed")
    ruled = [polish.collect(found, [], {})[0].replace("[ ]", "[x]") + " | waived: kept on purpose"]
    assert polish.collect(found, ruled, {}) == ruled
