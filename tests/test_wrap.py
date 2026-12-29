import pytest

import wrap


def check(text, box="dialogue"):
    out = wrap.pages(text, box)
    for page in out:
        assert len(page) <= wrap.ROWS[box]
        assert all(wrap.width(row) < wrap.WIDTH for row in page)
    return out


def test_short_page_is_untouched():
    assert wrap.fit(r"[Ales] What?\c[Di] Hey.\c", "dialogue") == r"[Ales] What?\c[Di] Hey.\c"


def test_long_page_splits_at_a_sentence_and_repeats_the_speaker():
    text = r"[Ales] " + "You burned the villages and called it mercy. " * 4 + r"Answer me!\c[Flare] No.\c"
    out = check(text)
    assert len(out) == 3
    assert out[0][-1].endswith("mercy.") and out[1][0].startswith("[Ales] ") and out[2] == ["[Flare] No."]
    # nothing lost but the row and page ends
    joined = " ".join(" ".join(p).removeprefix("[Ales] ") for p in out[:2])
    assert joined == text.split(r"\c")[0].removeprefix("[Ales] ")


def test_highlight_survives_a_split():
    out = check(r"\b1[De-Su] " + "I am the heart that mothers every living thing here. " * 4 + r"End.\b0\c")
    assert out[0][0].startswith(r"\b1[De-Su] ") and out[0][-1].endswith(r"\b0")
    assert out[1][0].startswith(r"\b1[De-Su] ") and out[1][-1].endswith(r"\b0")


def test_two_speakers_on_one_page_stay_on_rows():
    assert wrap.fit(r"[Titi] No.\n[Sui] No!\c", "dialogue") == r"[Titi] No.\n[Sui] No!\c"
    out = check(r"[Titi] " + "word " * 25 + r"end.\n[Sui] " + "other " * 20 + r"end.\c")
    assert next(p for p in out if "[Sui]" in "".join(p))[0].startswith("[Sui] ")


def test_the_last_page_is_not_a_stray_word():
    out = check("[Kasumi] It teaches us a valuable lesson. Any hunter who can't find it before the academics move in "
                "can stick to eating hamburgers for life.\\c")
    assert out[-1] == ["[Kasumi] hamburgers for life."]


def test_item_names_count_at_full_width():
    assert len(wrap.shown(r"\i24")) >= 12
    assert wrap.shown(r"\b1\$109\b0") == wrap.VARIABLE


def test_rows_are_measured_in_pixels():
    assert len(wrap.rows_of("i" * 60 + " " + "i" * 30)) == 1  # 90 narrow letters fit
    assert len(wrap.rows_of("M" * 13 + " " + "M" * 13)) == 2  # 27 wide ones do not


def test_stored_lists_are_centred_on_the_longest_row():
    rows = wrap.fit("   Cancel{lf}Change Hero{lf}    Save{lf}", "system_menu").split("{lf}")
    middles = [wrap.width(r) - wrap.width(r.strip()) / 2 for r in rows[:3]]
    assert rows[1] == "Change Hero" and rows[3] == ""
    assert max(middles) - min(middles) <= 4


def test_digits_never_join_a_code():
    assert wrap.encode(r"The numbers \b11, 2\b0.\c", "dialogue") == rb"The numbers\b1 1, 2\b0.\c"
    assert wrap.digits(r"line\n\b115 days") == r"line\b1\n15 days"
    with pytest.raises(ValueError):
        wrap.digits(r"[Titi]\b11, 2")


def test_book_page_glyph_limit():
    out = check("In the beginning there was one god. " * 20 + r"\c", "book")
    assert len(out) > 2
    assert all(len(wrap.shown("".join(p))) <= wrap.BOOK_GLYPHS for p in out)


def test_waits_stay_in_place():
    assert wrap.fit(r"Kasumi got the \b1\i20\b0.\w60\s\h", "dialogue") == r"Kasumi got the \b1\i20\b0.\w60\s\h"
