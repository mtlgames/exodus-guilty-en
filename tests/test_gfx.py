"""Graphics text and movie captions, independent of the original disc."""
import numpy as np
import pytest

import gfx


def test_every_row_has_a_kind_and_text():
    for name, (kind, text) in gfx.spec().items():
        assert kind == "keep" or kind in gfx.KINDS, name
        assert text.strip(), name


def test_captions_are_in_order_and_fit_the_screen():
    movies = gfx.captions_by_movie()
    assert sorted(movies) == ["MOV03", "MOV08", "MOV14", "MOV18", "MOV36", "MOV43"]
    for name, captions in movies.items():
        for *_, rows in captions:
            assert len(rows) <= 6 and max(map(len, rows)) <= 58, (name, rows)


def test_long_lines_are_condensed_or_refused():
    wide = gfx.line_mask("Overlord", gfx.SANS, 20).shape[1]
    assert gfx.line_mask("Overlord", gfx.SANS, 20, width=wide - 10).shape[1] < wide
    with pytest.raises(ValueError):
        gfx.line_mask("Overlord" * 9, gfx.SANS, 20, width=60)


def test_text_outside_the_image_is_an_error():
    with pytest.raises(ValueError):
        gfx.place(np.zeros((16, 40)), np.ones((10, 30)), 38, 2)
