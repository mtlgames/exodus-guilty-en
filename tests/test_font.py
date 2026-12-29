"""tools/font.py: the text font's file, its stored form and its place in the program."""
import struct

import pytest

import audit
import font

PRINTABLE = [chr(c) for c in range(font.FIRST, font.LAST + 1)]


def test_every_letter_fits_its_step_and_three_columns():
    for char in PRINTABLE:
        step, rows = font.glyphs()[char]
        assert font.ink(rows) <= step + 1 and 1 <= font.cells(char) <= 3
        assert bool(font.ink(rows)) == (char != " ")


def test_width_is_the_sum_of_the_steps():
    assert font.width("") == 0
    assert font.width("Ill") == font.advance("I") + 2 * font.advance("l") < font.width("Www")
    assert font.width("\u3000") == font.WIDE
    assert font.advance("*") == font.advance(" ")  # "* Equip" lines up with "  Equip"


def test_stored_letter_decodes_to_the_picture():
    for char in PRINTABLE:
        raw = font.data(char)
        columns = raw[0]
        rows = [[bool(raw[1 + r * columns + x // 8] >> (x % 8) & 1) for x in range(8 * columns)] for r in range(font.ROWS)]
        assert [[False] * 8 * columns] * font.BLANK + rows == font.bitmap(char)


def test_table_points_at_every_letter():
    base, size, free = 0x80070000, 0x8000, [0x80077000]
    log = audit.Log(bytes(size), bytes(size))

    def reserve(need):
        free[0] += need
        return free[0] - need

    table = font.patch(log, base, reserve)["FONTTAB"]
    for i, char in enumerate(PRINTABLE):
        entry, = struct.unpack_from("<I", log.exe, table - base + 4 * i)
        at = (entry & 0xFFFFFF | 0x80000000) - base
        assert entry >> 24 == font.advance(char)
        assert log.exe[at:at + len(font.data(char))] == font.data(char)


def test_a_letter_wider_than_its_step_is_refused(tmp_path, monkeypatch):
    good = f"U+0041 A {font.advance('A')}"
    text = font.FILE.read_text(encoding="utf-8")
    assert good in text
    text = text.replace(good, "U+0041 A 9")
    (tmp_path / "dialogue.txt").write_text(text, encoding="utf-8")
    monkeypatch.setattr(font, "FILE", tmp_path / "dialogue.txt")
    font.glyphs.cache_clear()
    with pytest.raises(ValueError, match="wider than its step"):
        font.glyphs()
    monkeypatch.undo()
    font.glyphs.cache_clear()
