import pytest

import polish
import review
import review_fixes
import story_verdicts

CHAPTER = ">> C080_0049 |  | 何を言ってるのかわからねぇな。\n   I got no clue what you're saying.\n## END - 1 entries\n"
CLEAN = "### Issues\n#### Critical\nNone.\n### Assessment\n`ok` - Read all 1 entries.\n"
ISSUE = '#### Important\nC080_0049 - gist - flat - "I got no clue" => "Beats me"\n### Assessment\nissue - 1 entries.\n'


@pytest.fixture
def story(tmp_path, monkeypatch):
    """A repo with one chapter, and a reviewer that writes `story.says`."""
    monkeypatch.setattr(review, "ROOT", tmp_path)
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

    def agent(command, input, **_):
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
    story.says = CLEAN.replace("all 1 ", "some ")
    assert story.review()[1] == 1 and story.verdict() == "issue"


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
