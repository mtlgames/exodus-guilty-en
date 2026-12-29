"""tools/viewer.py: the page model and the pixel check, on a drawn page."""
import struct
import sys
from pathlib import Path

import numpy
import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
pytest.importorskip("skill")
import font  # noqa: E402
import viewer  # noqa: E402

GLYPHS = {c: numpy.array(font.bitmap(c), bool) for c in map(chr, range(font.FIRST, font.LAST + 1))}
EMPTY = numpy.full((66, 512), 30, numpy.int16)


def draw(cells):
    shot = EMPTY.copy()
    for (row, left), (char, _) in cells.items():
        y, x, glyph = viewer.MARGIN + viewer.PITCH * row, viewer.MARGIN + left, GLYPHS[char]
        shot[y:y + glyph.shape[0], x:x + glyph.shape[1]][glyph] = 240
    return shot


def pages(text):
    page = viewer.Pages()
    page.print(text, ["Torch"] * 40)
    return [cells for cells, _ in page.done]


def test_pages_split_and_items():
    first, second = pages(r"ab\nc\c\b1\i3\b0!\s")
    assert "".join(c for c, _ in first.values()) == "abc" and (1, 0) in first
    assert "".join(c for c, _ in second.values()) == "Torch!"


def test_menu_passes_show_every_answer():
    def answer(text, need=None):
        return struct.pack("<4H", text, *((0, 0, 0) if need is None else (0x24, 0x2001, need)))
    lists = [[answer(1), answer(2)], [answer(3, 0), answer(4, 1)], [answer(5)]]  # answers, then a submenu for each
    raw = struct.pack("<H", 0x67) + b"".join(struct.pack("<H", len(x)) + b"".join(x) for x in lists)
    passes = viewer.menu_passes(raw)
    assert [texts for _, texts in passes] == [[1, 2, 3], [2, 5], [1, 2, 4], [2, 5]]
    assert all(len(version) == len(raw) for version, _ in passes)
    with pytest.raises(ValueError):
        viewer.menu_passes(raw + b"\0\0")


@pytest.mark.parametrize("shown, ok", [("Ul Arc", True),("Ul Ar", False), ("Ul Arch", False), (None, False)])
def test_place_label(tmp_path, shown, ok):
    path = tmp_path / "label.png"
    if shown is not None:
        shot = numpy.zeros((240, 640), numpy.uint8)
        x = 560 - font.width(shown)
        for char in shown:
            glyph = GLYPHS[char]
            shot[20:35, x:x + glyph.shape[1]][glyph] = 240
            x += font.advance(char)
        Image.fromarray(shot).save(path)
    assert viewer.label_drawn(path, "Ul Arc", GLYPHS) == ok


@pytest.mark.parametrize("shown, ok", [("Hello there", True),("Hallo there", False), ("Hello there!", False),
                                       ("Hello ther", False), ("Hello  there", False)])
def test_wrong_text_is_caught(shown, ok):
    (want,), (got,) = pages(r"Hello there\c"), pages(shown + r"\c")
    bad, extra = viewer.difference(draw(got), EMPTY, want, GLYPHS)
    assert (not bad and extra <= viewer.STRAY) == ok
