"""English captions for the movies with burned-in Japanese, drawn at run time (tools/asm/captions.asm).

gfx/movies.tsv: movie, start and end in seconds, Japanese, English ("|" = new row), speaker ("?" = not sure),
box = x0,y0,x1,y1 of the Japanese in the 320x240 frame. The overlay darkens a panel over the box and prints the
English on it, so no video is re-encoded and the patch carries no footage.

The code and its data sit in library functions nothing in the game calls or points at (DEAD).
"""
import functools
import struct

from PIL import Image, ImageDraw, ImageFont

import font
import gfx

ROOT = gfx.ROOT
FPS = 15
FONT, SIZE, ROWS, PITCH = "LiberationSans-Bold.ttf", 12, 14, 13
MAX_ROW = 312
# characters per second a viewer can read: a spoken line, a narration card that has no voice
SPEED = {"speech": 17, "narration": 18}
EXE_BASE = 0x80010000 - 0x800
CODE = (0x8004E1E0, 1048)
DEAD = [(0x80044808, 796), (0x8002AD18, 608), (0x80017EF4, 516), (0x80019978, 516), (0x8004C8E0, 504),
        (0x8001A1D8, 456), (0x8004C6E0, 428), (0x80014790, 356), (0x800322A8, 352), (0x80035578, 344),
        (0x8001B010, 328), (0x8004EC34, 312), (0x8005CB78, 308), (0x800495D0, 304), (0x80062AE0, 300),
        (0x8004A444, 296), (0x8002EAB4, 288), (0x800328D4, 288), (0x8006415C, 288), (0x80064384, 288),
        (0x8001BF70, 284), (0x8004B80C, 276), (0x8005E0AC, 272), (0x8001CF34, 268), (0x8004C0DC, 268)]


def rows():
    out = []
    for line in (ROOT / "gfx/movies.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        movie, start, end, japanese, english, speaker, box = line.split("\t")
        out.append((movie, float(start), float(end), japanese, english.split("|"), speaker,
                    [int(v) for v in box.split(",")]))
    return out


@functools.lru_cache(None)
def glyph(char):
    """(width, ROWS row masks; bit 0 = left column)."""
    font = ImageFont.truetype(str(ROOT / "fonts" / FONT), SIZE)
    width = max(3, round(font.getlength(char)))
    image = Image.new("1", (16, ROWS), 0)
    draw = ImageDraw.Draw(image)
    draw.fontmode = "1"
    left = max(0, -font.getbbox(char)[0])  # j starts left of its origin: move it in, or its hook is cut off
    draw.text((left, 0), char, font=font, fill=1)
    width = max(width, (image.getbbox() or (0, 0, 0, 0))[2])
    return width, [sum(1 << x for x in range(16) if image.getpixel((x, y))) for y in range(ROWS)]


def width(text):
    return sum(glyph(c)[0] for c in text)


def panel(box, lines):
    """The darkened area: the Japanese and the English, x on a 4-pixel step (the overlay writes words)."""
    x0, y0, x1, y1 = box
    wide = max(width(t) for t in lines) + 6
    tall = PITCH * len(lines) + 3
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    x0, x1 = min(x0 - 3, cx - wide / 2), max(x1 + 3, cx + wide / 2)
    y0, y1 = min(y0 - 2, cy - tall / 2), max(y1 + 2, cy + tall / 2)
    if y1 > 238:
        y0, y1 = y0 - (y1 - 238), 238
    return max(0, int(x0) // 4 * 4), int(y0), min(320, -(-int(x1 + 0.99) // 4) * 4), int(y1)


def layout(box, lines):
    """(panel, [(x, y, text)])."""
    x0, y0, x1, y1 = panel(box, lines)
    centre = min(max((box[0] + box[2]) / 2, max(width(t) for t in lines) / 2 + 2), 318 - max(map(width, lines)) / 2)
    top = (y0 + y1 - PITCH * len(lines)) // 2
    return (x0, y0, x1, y1), [(int(centre - width(t) / 2), top + PITCH * i, t) for i, t in enumerate(lines)]


def problems():
    found, last = [], {}
    for movie, start, end, _, lines, speaker, box in rows():
        name = f"{movie} {start}"
        if not last.get(movie, 0) <= start < end:
            found.append(f"{name}: caption empty, out of order or overlapping")
        last[movie] = end
        if not speaker.strip() or not all(t.strip() and t.isascii() for t in lines):
            found.append(f"{name}: speaker or English missing, or not ASCII")
        kind = "narration" if speaker == "narration" else "speech"
        speed = len(" ".join(lines)) / (end - start)
        if speed > SPEED[kind]:
            found.append(f"{name}: {speed:.1f} characters per second ({kind} limit {SPEED[kind]})")
        found += [f"{name}: row {t!r} is {width(t)} px (limit {MAX_ROW})" for t in lines if width(t) > MAX_ROW]
        if not (0 <= box[0] < box[2] <= 320 and 0 <= box[1] < box[3] <= 240):
            found.append(f"{name}: bad box")
    return found


def patch(log):
    """Write the caption data and the text font (tools/font.py) through log (audit.Log). Returns the armips equates."""
    if bad := problems():
        raise ValueError("\n".join(bad))
    free = [[address, size] for address, size in DEAD]
    pieces = []

    def reserve(size):
        need = (size + 3) & ~3
        for block in free:
            if block[1] >= need:
                at = block[0]
                block[0] += need
                block[1] -= need
                return at
        raise ValueError(f"no dead-code room left for {need} bytes of caption data")

    def fill(address, data):
        pieces.append((address - EXE_BASE, data))

    def put(data):
        at = reserve(len(data))
        fill(at, data)
        return at

    # the two tables need the largest pieces: take them first
    table_at, glyphs_at = reserve(16 * len(rows()) + 16), reserve(4 * 95)
    caps, used = [], set()
    for movie, start, end, _, lines, _, box in rows():
        (x0, y0, x1, y1), placed = layout(box, lines)
        text = b"".join(struct.pack("<HB", x, y) + t.encode("ascii") + b"\0" for x, y, t in placed) + bytes(3)
        used |= set("".join(lines))
        caps.append((int(movie[3:]), round(start * FPS) + 1, round(end * FPS), x0, x1, y0, y1, text))
    glyphs = [0] * 95
    for char in sorted(used):
        w, masks = glyph(char)
        glyphs[ord(char) - 32] = put(struct.pack(f"<BB{ROWS}H", w, 0, *masks))
    table = b"".join(struct.pack("<BBHHHHBBI", movie, 0, start, end, x0, x1, y0, y1, put(text))
                     for movie, start, end, x0, x1, y0, y1, text in caps) + bytes(16)
    fill(table_at, table)
    fill(glyphs_at, struct.pack("<95I", *glyphs))
    equates = {"CAPCODE": CODE[0], "CAPEND": CODE[0] + CODE[1], "CAPS": table_at, "GLYPHS": glyphs_at,
               "CAPSTATE": put(bytes(16))}
    covered = bytearray(len(log.exe))

    def taken(size):
        at = reserve(size)
        covered[at - EXE_BASE:at - EXE_BASE + size] = b"\1" * size
        return at

    equates |= font.patch(log, EXE_BASE, taken)
    # The rest of the dead functions becomes break instructions: a call into one would stop the game in QA, not
    # misbehave quietly. CODE is the assembler's (tools/asm/captions.asm fills all of it).
    for at, data in pieces:
        covered[at:at + len(data)] = b"\1" * len(data)
        log.put(at, data, "caption data")
    for address, size in DEAD:
        start, breaks = address - EXE_BASE, struct.pack("<I", 0x0D) * (size // 4)
        at = start
        while at < start + size:
            end = at
            while end < start + size and not covered[end]:
                end += 1
            if end > at:
                log.put(at, breaks[at - start:end - start], "dead code fill")
            at = end + 1
    return equates
