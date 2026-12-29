import batches


def problems(jp, en, box="dialogue", key="X_0000"):
    return batches.problems({"id": key, "jp": jp, "box": box}, en, [])


def test_good_dialogue_passes():
    jp = "【アーレス】なんだと！？\\c【ディー】‥‥‥‥。\\c"
    assert problems(jp, "[Ales] What!?\\c[Di] ...\\c") == []


def test_pages_and_speakers_must_match():
    jp = "【アーレス】なに。\\c【ディー】おい。\\c"
    assert any("speakers" in p for p in problems(jp, "[Di] What.\\c[Ales] Hey.\\c"))
    assert any("control codes" in p for p in problems(jp, "[Ales] What.\\n[Di] Hey.\\c"))
    assert any("space after" in p for p in problems(jp, "[Ales]What.\\c[Di] Hey.\\c"))
    assert any("empty" in p for p in problems(jp, "[Ales] What.\\c\\c"))


def test_codes_text_and_width():
    assert any("control codes" in p for p in problems("\\b1\\i20\\b0だ。\\c", "It's the glider.\\c"))
    assert any("unencodable" in p for p in problems("はい。\\c", "Caf\u00e9.\\c"))
    assert any("backslash" in p for p in problems("はい。\\c", "Yes.\\q\\c"))
    assert any("digit right after" in p for p in problems("\\b1１\\b0\\c", "\\b11\\b0\\c"))
    assert any("limit" in p for p in problems("はい", "x" * 60, "choice"))
    assert not any("limit" in p for p in problems("はい", "x" * 35, "choice"))
    assert any("22 letters limit" in p for p in problems("はい", "i" * 23, "location"))
    assert any("tighten" in p for p in problems("【アイ】はい。\\c", "[Ai] " + "word " * 80 + "\\c"))


def test_two_digit_items_are_not_a_digit_after_a_code():
    assert problems("\\b1\\i21\\b0だ。\\c", "It's the \\b1\\i21\\b0.\\c") == []


def test_a_string_that_goes_on_in_the_next_one_keeps_its_space():
    assert batches.wrap.fit("[Tatsuta] Hey, ", "dialogue") == "[Tatsuta] Hey, "
    assert problems("【タツタの声】おいっ、", "[Tatsuta's Voice] Hey, ") == []


def test_menus_and_answers():
    assert problems("決定{lf}", "Confirm{lf}", "password_menu", "EXE_03138") == []
    assert problems("さかな", "FISH", "answer") == []
    assert problems("やま", "MOUNTAIN", "answer") == []  # the build raises the entry limit to 8
    assert problems("さかな", "MOUNTAINS", "answer") != []


def test_scene_order():
    names = ["B010", "A_MAIN", "A010", "A_START", "TREDIAN", "C_START"]
    from pathlib import Path
    assert sorted(names, key=lambda n: batches.scene_order(Path(n + ".json"))) == \
        ["A_START", "A010", "A_MAIN", "B010", "C_START", "TREDIAN"]


def test_every_entry_is_in_one_chapter():
    assert not {batches.entry_key(e) for _, _, es in batches.docs() for e in es} - \
        {batches.entry_key(e) for _, es in batches.story(batches.ROOT / "docs/synopsis.md") for e in es}
