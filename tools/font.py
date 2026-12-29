"""The English text font: proportional, up to 24 pixels wide, 15 rows (tools/asm/font.asm draws it).

The screen is 640x240, so a pixel is twice as tall as it is wide: letters need about twice the columns they have rows,
or they look squeezed as the game's own 8x15 Latin letters do. fonts/dialogue.txt holds the letters as text, one block a
character: "U+0041 A 16" (code, character, advance in pixels), then ROWS lines of "." and "#". Edit it by hand.

    python -X utf8 tools/font.py "some text"          its width in pixels
    python -X utf8 tools/font.py --bake               make fonts/dialogue.txt again (needs freetype-py; loses hand edits)
"""
import functools
import struct
import sys

import cdimg

ROOT = cdimg.ROOT
FILE = ROOT / "fonts/dialogue.txt"
SOURCE, SIZE = ROOT / "fonts/LiberationSans-Regular.ttf", (24, 13)  # pixels per em, across and down
FIRST, LAST = 32, 126
CELL, HEIGHT = 8, 15  # a letter takes 1 to 3 columns of 8 pixels in video memory
BLANK, ROWS = 1, 14  # the top row is always empty and is not stored
BASELINE = 12
WIDE = 20  # a full-width character's step
OLD_FONT = (0x800732B8, 96 * 16)  # the game's 8x15 Latin letters: only the replaced printer read them


@functools.lru_cache(None)
def glyphs():
    """{character: (advance, [ROWS strings of . and #])}."""
    out, lines = {}, [x for x in FILE.read_text(encoding="utf-8").splitlines() if x and x[0] in "U.#" and x[:2] != "# "]
    if len(lines) != (LAST - FIRST + 1) * (ROWS + 1):
        raise ValueError(f"{FILE.name}: {len(lines)} lines")
    for i in range(0, len(lines), ROWS + 1):
        code, *_, step = lines[i].split(" ")
        rows = lines[i + 1:i + 1 + ROWS]
        char = chr(int(code[2:], 16))
        if len({len(r) for r in rows}) != 1 or any(set(r) - set(".#") for r in rows) or len(rows[0]) > 3 * CELL:
            raise ValueError(f"{FILE.name}: {code} is not {ROWS} equal rows of at most {3 * CELL}")
        if ink(rows) > int(step) + 1:
            raise ValueError(f"{FILE.name}: {code} is wider than its step")
        out[char] = int(step), rows
    if "".join(sorted(out)) != "".join(map(chr, range(FIRST, LAST + 1))):
        raise ValueError(f"{FILE.name}: not the printable ASCII characters")
    return out


def ink(rows):
    """Columns up to the last inked one."""
    return max((len(r.rstrip(".")) for r in rows), default=0)


def advance(char):
    return glyphs()[char][0] if char.isascii() else WIDE


def width(text):
    return sum(map(advance, text))


def cells(char):
    return max(1, -(-ink(glyphs()[char][1]) // CELL))


def bitmap(char):
    """HEIGHT lists of booleans, 8 * cells(char) wide, as on the screen."""
    size = CELL * cells(char)
    rows = ["." * size] * BLANK + [r.ljust(size, ".")[:size] for r in glyphs()[char][1]]
    return [[c == "#" for c in r] for r in rows]


def data(char):
    """Column count, then the stored rows, a byte a column (bit 0 = left pixel)."""
    rows = bitmap(char)[BLANK:]
    return bytes([cells(char)]) + bytes(sum(row[8 * c + b] << b for b in range(8)) for row in rows for c in range(cells(char)))


def patch(log, base, reserve):
    """Write the letters and their table through log (audit.Log). reserve(size): an address in free room.
    Returns the armips equates."""
    table = OLD_FONT[0]  # the largest piece: the free room elsewhere is in small blocks
    at, end = table + 4 * (LAST - FIRST + 1), sum(OLD_FONT)
    entries = []
    for char in map(chr, range(FIRST, LAST + 1)):
        letter = data(char)
        if at + len(letter) <= end:
            address, at = at, at + len(letter)
        else:
            address = reserve(len(letter))
        log.put(address - base, letter, f"font {ord(char):#x}")
        entries.append(advance(char) << 24 | address & 0xFFFFFF)
    log.put(table - base, struct.pack(f"<{len(entries)}I", *entries), "font table")
    return {"FONTTAB": table}


def bake():
    import freetype
    face = freetype.Face(str(SOURCE))
    face.set_char_size(SIZE[0] * 64, SIZE[1] * 64, 72, 72)
    out = [f"# The English text font. Letters drawn from {SOURCE.name} (OFL 1.1) at {SIZE[0]}x{SIZE[1]} by tools/font.py --bake.",
           "# Code, character, advance; then 14 rows. Edit by hand, then build."]
    for code in range(FIRST, LAST + 1):
        face.load_char(chr(code), freetype.FT_LOAD_RENDER | freetype.FT_LOAD_TARGET_MONO)
        slot, b = face.glyph, face.glyph.bitmap
        left, top = max(0, slot.bitmap_left), BASELINE - slot.bitmap_top - BLANK
        size = max(1, left + b.width)
        rows = [["."] * size for _ in range(ROWS)]
        for y in range(b.rows):
            for x in range(b.width):
                if b.buffer[y * b.pitch + (x >> 3)] >> (7 - (x & 7)) & 1:
                    rows[top + y][left + x] = "#"
        out += [f"U+{code:04X} {chr(code)} {slot.advance.x >> 6}", *map("".join, rows)]
    FILE.write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1:] == ["--bake"]:
        bake()
    else:
        for text in sys.argv[1:]:
            print(width(text), text)
