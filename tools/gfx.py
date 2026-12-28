"""Text drawn as graphics, redrawn in English from the original disc and gfx/*.tsv. No game art is kept in the repo.

Usage (from the repo root):
  python -X utf8 tools/gfx.py [NAME..]   previews of the redrawn images: work/gfx/en/, before/after in work/gfx/pair/
  python -X utf8 tools/gfx.py --check    every row of docs/re/graphics.md is redrawn here or ruled "keep"

gfx/text.tsv: file, kind, English ("|" = next line). Kinds are the functions in KINDS below.
Build: edit(name, data) returns the member's new bytes (decompressed !SD! data in, the same out).
The game shows 640x240, so a pixel is half as wide as it is high: letters are drawn about twice as wide.
"""
import functools
import json
import pathlib
import re
import struct
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import cdimg
import markers
import sdlz
import tim

ROOT = pathlib.Path(__file__).resolve().parent.parent
SPEC = ROOT / "gfx/text.tsv"
SANS, SLANT, SERIF = "LiberationSans-Bold.ttf", "LiberationSans-BoldItalic.ttf", "LiberationSerif-Bold.ttf"
CREDIT_X = 479  # the credits are centred here
SAVE_POINTERS, SAVE_NAMES, SAVE_CELL = 0x68910, 59, (166, 16)
SAVE_SEEN = 12  # rows of a cell that show: the Total Time strip covers the rest
EXE_BASE = 0x80010000 - 0x800
SCALE = 8


# --- letters -------------------------------------------------------------------------------------------------------

@functools.lru_cache(None)
def face(font):
    return ImageFont.truetype(str(ROOT / "fonts" / font), 128)


def line_mask(text, font, height, width=None, stretch=1.7, squeeze=0.85):
    """Coverage 0..1 of one line; height = pixels from ascender to descender. Condensed when wider than `width`."""
    f = face(font)
    up, down = f.getmetrics()
    w = max(1, round(f.getlength(text)))
    big = Image.new("L", (w + 64, up + down), 0)
    ImageDraw.Draw(big).text((32, 0), text, font=f, fill=255)
    k = height / (up + down)
    out = round((w + 64) * k * stretch)
    if width and w * k * stretch > width:
        if width / (w * k * stretch) < squeeze * 0.6:
            raise ValueError(f"{text!r} is too long for {width} pixels")
        out = round((w + 64) * k * stretch * width / (w * k * stretch))
    small = big.resize((out, height), Image.Resampling.LANCZOS if height < 14 else Image.Resampling.BOX)
    a = np.asarray(small, float) / 255
    cols = np.flatnonzero(a.max(0) > 0.02)
    return a[:, cols[0]:cols[-1] + 1]


def place(cover, mask, x, y, align="c"):
    """Put a line's mask on the canvas `cover`; x is its centre, left or right edge."""
    h, w = mask.shape
    x = round(x - {"c": w / 2, "l": 0, "r": w}[align])
    if x < 0 or y < 0 or x + w > cover.shape[1] or y + h > cover.shape[0]:
        ys, xs = np.nonzero(mask > 0.02)
        if x + xs.min() < 0 or x + xs.max() >= cover.shape[1] or y + ys.min() < 0 or y + ys.max() >= cover.shape[0]:
            raise ValueError(f"text at {x},{y} {w}x{h} leaves the {cover.shape[1]}x{cover.shape[0]} image")
    y0, x0 = max(0, -y), max(0, -x)
    part = mask[y0:cover.shape[0] - y, x0:cover.shape[1] - x]
    view = cover[max(0, y):max(0, y) + part.shape[0], max(0, x):max(0, x) + part.shape[1]]
    np.maximum(view, part, out=view)


# --- TIM images ----------------------------------------------------------------------------------------------------

class Picture:
    """One TIM inside a member, as RGB for drawing; save() writes only the pixels that changed."""

    def __init__(self, data):
        self.data = data
        self.at, self.bpp, clut, self.w, self.h, self.px = tim.find(data)[0]
        self.start = data.index(self.px, self.at)
        self.pal = clut and np.array([[(c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3] for c in clut[0]], float)
        self.old = np.asarray(tim.image((self.at, self.bpp, clut, self.w, self.h, self.px)), float)
        self.rgb = self.old.copy()
        self.used = None  # palette entries new pixels may take; None = every entry the image uses
        # A colour word of 0 is see-through on the PlayStation: solid=True keeps black ink from becoming it.
        self.solid = False
        self.clear = np.array([c & 0xFFFF == 0 for c in clut[0]]) if clut else None

    def index(self):
        raw = np.frombuffer(self.px, np.uint8)
        if self.bpp == 4:
            raw = np.stack([raw & 15, raw >> 4], 1).reshape(-1)
        return raw.reshape(self.h, self.w).copy()

    def quantized(self, rgb, mask):
        idx = self.index()
        used = np.array(sorted(self.used)) if self.used is not None else np.unique(idx)
        if self.solid:
            used = used[~self.clear[used]]
        ys, xs = np.nonzero(mask)
        for lo in range(0, len(ys), 4096):
            p = rgb[ys[lo:lo + 4096], xs[lo:lo + 4096]]
            d = ((p[:, None, :] - self.pal[used][None]) ** 2 * (0.3, 0.59, 0.11)).sum(2)
            idx[ys[lo:lo + 4096], xs[lo:lo + 4096]] = used[d.argmin(1)]
        return idx

    def save(self):
        rgb = np.clip(self.rgb, 0, 248)
        mask = np.abs(rgb - self.old).max(2) >= 1
        if self.bpp == 16:
            px = np.frombuffer(self.px, "<u2").reshape(self.h, self.w).copy()
            c = (rgb[mask] / 8).round().astype(np.uint16)
            new = c[:, 0] | c[:, 1] << 5 | c[:, 2] << 10 | px[mask] & 0x8000
            if self.solid:
                new[new == 0] = 0x0421  # the darkest solid grey
            px[mask] = new
            px = px.tobytes()
        else:
            px = pack(self.quantized(rgb, mask), self.bpp)
        return self.data[:self.start] + px + self.data[self.start + len(self.px):]

    def blend(self, cover, colour, box=None):
        x, y = (box or (0, 0))[:2]
        h, w = cover.shape
        view = self.rgb[y:y + h, x:x + w]
        view += (np.array(colour, float) - view) * np.clip(cover, 0, 1)[..., None]


def pack(idx, bpp):
    flat = idx.astype(np.uint8).reshape(-1)
    return (flat if bpp == 8 else flat[::2] | flat[1::2] << 4).astype(np.uint8).tobytes()


def grow(mask, x, y):
    return cv2.dilate(mask.astype(np.uint8), np.ones((2 * y + 1, 2 * x + 1), np.uint8)) > 0


def inpaint(rgb, mask, radius=4):
    img = np.clip(rgb, 0, 255).astype(np.uint8)
    out = cv2.inpaint(img, mask.astype(np.uint8), radius, cv2.INPAINT_TELEA).astype(float)
    rgb[mask] = out[mask]


# --- kinds ---------------------------------------------------------------------------------------------------------

BASE = {"G0005B.EVC": "G0005.EVC"}  # the picture a card lies on: same name without its letter
DARK = {"A170C.BGG"}  # its picture is a different crop: fill from the card itself


def card(name, data, lines):
    """White serif lines on a darkened strip of the scene. The strip under the letters comes from the clean scene."""
    p = Picture(data)
    x, y = struct.unpack_from("<2H", data, 8)
    lum = p.old.min(2)
    body = np.zeros((p.h, p.w), bool)
    body[8:p.h - 4, 12:p.w - 12] = True
    text = grow((lum > 118) & body, 3, 2)
    if name in DARK:
        inpaint(p.rgb, text)
    else:
        base = Picture(member(BASE.get(name) or name.replace(name.split(".")[0], name.split(".")[0][:-1]))).old
        base = base[y:y + p.h, x:x + p.w]
        full = np.zeros_like(p.old)
        full[:base.shape[0], :base.shape[1]] = base
        for _ in range(2):  # the second round also takes the fainter strokes the first strip shows up
            shade = np.clip((p.old.sum(2) + 6) / (full.sum(2) + 6), 0, 1.2) * 200
            shade = cv2.inpaint(cv2.medianBlur(shade.astype(np.uint8), 5), text.astype(np.uint8), 6, cv2.INPAINT_TELEA)
            fill = full * (cv2.GaussianBlur(shade.astype(float), (0, 0), 4, 2) / 200)[..., None]
            text |= grow((p.old - fill > 26).all(2) & body, 2, 1)
        p.rgb[text] = fill[text]
    size, pitch = CARD[name]
    ys, xs = np.nonzero((lum > 118) & body)
    middle, centre = (ys.min() + ys.max() + 1) / 2, (xs.min() + xs.max() + 1) / 2
    cover = np.zeros((p.h, p.w))
    top = middle - (pitch * (len(lines) - 1) + size) / 2
    for i, line in enumerate(lines):
        mask = line_mask(line, SERIF, size, width=p.w - 60, stretch=1.9)
        place(cover, mask, min(max(centre, mask.shape[1] / 2 + 20), p.w - 20 - mask.shape[1] / 2), round(top + i * pitch))
    p.blend(cover, (240, 240, 240))
    return p.save()


CARD = {name: (25, 26) for name in ("A140C.BGG", "A170C.BGG", "A410B.BGG", "A420B.BGG", "A540B.BGG", "A620B.BGG")}
CARD |= {"A010B.BGG": (25, 25), "C070B.BGG": (30, 30), "C490D.BGG": (32, 32), "G0005B.EVC": (22, 23)}


def credit(name, data, lines):
    """White letters on black, redrawn at the width the English needs and centred like the rest of the roll."""
    p = Picture(data)
    x, y, w, h = struct.unpack_from("<4H", data, 8)
    if lines == ["Abel Co., Ltd."]:  # the logo stays, the company name below it changes
        rows = slice(36, p.h)
        p.rgb[rows] = 0
        cover = np.zeros((p.h - 34, p.w))
        place(cover, line_mask(lines[0], SANS, 12, width=p.w - 8), p.w / 2, 0)
        p.blend(cover, (255, 255, 255), (0, 34))
        return p.save()
    pitch = h / len(lines)
    for size in range(h + 3 if len(lines) == 1 else 15, 7, -1):
        masks = [line_mask(t, SANS, size, stretch=1.6) if t else None for t in lines]
        if max((m.max(1) > 0.02).sum() for m in masks if m is not None) <= pitch + (len(lines) > 1):
            break
    width = max(m.shape[1] for m in masks if m is not None) + 4
    width += width & 1
    cover = np.zeros((h, width))
    for i, mask in enumerate(masks):
        if mask is not None:
            ys = np.flatnonzero(mask.max(1) > 0.02)
            mid = (i + 0.5) * pitch - 0.5
            trim = mask[ys[0]:ys[-1] + 1]
            place(cover, trim, width / 2, min(max(0, round(mid - trim.shape[0] / 2)), h - trim.shape[0]))
    grey = p.pal.mean(1)
    used = np.unique(p.index())
    want = cover.clip(0, 1) * grey[used].max()
    idx = used[np.abs(want[..., None] - grey[used]).argmin(2)]
    head = bytearray(data[:p.start])
    struct.pack_into("<2H", head, 8, CREDIT_X - width // 2, y)
    struct.pack_into("<H", head, 12, width)
    size_field = p.start - 12
    vx, vy = struct.unpack_from("<2H", data, size_field + 4)
    struct.pack_into("<I4H", head, size_field, 12 + width * h, vx, vy, width // 2, h)
    return bytes(head) + pack(idx, 8) + data[p.start + len(p.px):]


def places(name, data, lines):
    """The save screen's place names: the same English as the location strings in script/EXE.json."""
    p = Picture(data)
    exe = cdimg.EXE.read_bytes()
    rows = json.loads((ROOT / "script/EXE.json").read_text(encoding="utf-8"))
    english = {r["offset"]: r["en"] for r in rows}
    w, h = SAVE_CELL
    ground = p.old[0, 0]
    p.rgb[:SAVE_NAMES * h, :w] = ground
    for i in range(SAVE_NAMES):
        at = struct.unpack_from("<I", exe, SAVE_POINTERS + 4 * i)[0] - EXE_BASE
        text = english.get(at) or ("Can't select" if i == SAVE_NAMES - 1 else None)
        if not text:
            raise ValueError(f"place name {i} at {at:#x} has no English in script/EXE.json")
        cover = np.zeros((h, w))
        place(cover, line_mask(text, SANS, 12, width=w - 14, stretch=1.6), w / 2, -1)
        if (cover[SAVE_SEEN:] > 0.1).any():
            raise ValueError(f"{text!r} reaches under the save screen's Total Time strip")
        p.blend(cover, (8, 8, 0), (0, i * h))
    return p.save()


def sysmenu(name, data, lines):
    """The brushed-metal button help. The metal under the old letters is copied from the same rows further right."""
    p = Picture(data)
    left = 48
    text = np.zeros((p.h, p.w), bool)
    text[6:108, left:210] = p.old[6:108, left:210].min(2) > 176
    text = grow(text, 2, 1)
    inpaint(p.rgb, text, 3)
    for line, y in zip(lines, (8, 26, 43, 70, 91), strict=True):
        mask = line_mask(line, SANS, 17, width=p.w - left - 6, stretch=1.45)
        cover = np.zeros((p.h, p.w))
        place(cover, mask, left + 2, y, "l")
        p.blend(cover, (216, 216, 216))
    return p.save()


def flat(name, data, lines):
    """Lines on a flat ground: rectangle, text colour, one (x, y, height) per line."""
    p = Picture(data)
    (x, y, w, h), colour, spots = FLAT[name]
    ground = np.median(p.old[y:y + h, x:x + w].reshape(-1, 3), 0)
    p.rgb[y:y + h, x:x + w] = ground
    cover = np.zeros((p.h, p.w))
    for line, (lx, ly, size) in zip(lines, spots, strict=True):
        place(cover, line_mask(line, SANS, size, width=x + w - lx, stretch=1.5), lx, ly, "l")
    p.blend(cover, colour)
    return p.save()


FLAT = {
    "ITEM.GTZ": ((397, 176, 112, 30), (248, 248, 248), [(400, 175, 14), (400, 189, 14)]),
    "SUJIGAME.TIO": ((32, 194, 220, 45), (0, 160, 60), [(33, 194, 14), (33, 207, 14), (33, 219, 14)]),
}


# The password screen. A letter's cell is the one the engine reads for it: tools/markers.py CELLS.

def letters():
    for i, cell in enumerate(markers.CELLS):
        yield chr(65 + i), cell % 17, cell // 17


def board(name, data, lines):
    """KANABASE: the board. Kana cells become the Latin letters, the title is redrawn."""
    p = Picture(data)
    p.solid = True
    dark = p.old.max(2) < 170
    area = np.zeros((p.h, p.w), bool)
    area[69:192, 30:612] = True
    area[192:216, 30:420] = True
    area[13:37, 208:436] = True
    text = grow(dark & area, 2, 1)
    inpaint(p.rgb, text, 3)
    cover = np.zeros((p.h, p.w))
    place(cover, line_mask(lines[0], SANS, 25, width=210), 322, 14)
    for c, col, row in letters():
        place(cover, line_mask(c, SANS, 23, stretch=1.7), 55 + 33 * col, 68 + 25 * row)
    p.blend(cover, (0, 0, 0))
    return p.save()


def keys(name, data, lines):
    """KANA.TIO: 32x16 cells without the grid's gaps, white on black, then the two action words."""
    p = Picture(data)
    p.rgb[:80, :480] = 0
    p.rgb[80:96, 416:480] = 0
    cover = np.zeros((p.h, p.w))
    for c, col, row in letters():
        place(cover, line_mask(c, SANS, 17, stretch=1.7), 32 * (col - (col > 5) - (col > 11)) + 16, 16 * row)
    for word, x in zip(lines, (432, 464), strict=True):
        place(cover, line_mask(word, SANS, 13, width=30, stretch=1.4), x, 81)
    p.blend(cover, (255, 255, 255))
    return p.save()


def typed(name, data, lines):
    """KANAFONT: what appears in the answer field. Cell = (second byte + 0x61) % 256, 7 to a row of 34x17, of which the
    patched game draws the left 26 pixels (tools/asm/patches.asm)."""
    p = Picture(data)
    p.solid = True
    exe = cdimg.EXE.read_bytes()
    ground = p.old[p.h - 1, p.w - 1]
    p.rgb[:] = ground
    cover = np.zeros((p.h, p.w))
    for i, cell in enumerate(markers.CELLS):
        n = (exe[0x68400 + 2 * cell + 1] + 0x61) & 0xFF
        place(cover, line_mask(chr(65 + i), SANS, 18, stretch=1.5), 34 * (n % 7) + 13, 17 * (n // 7) - 1)
    p.blend(cover[:p.h], (0, 0, 0))
    return p.save()


def logo(name, data, lines):
    """The title logo already says EXODUS Guilty: its kana subtitle and that line's shadow are painted out."""
    p = Picture(data)
    right = 222 if name == "OPT64K.64K" else 322
    top = 148 if name == "OPT64K.64K" else 138
    mask = np.zeros((p.h, p.w), bool)
    zone = np.s_[137:158, 134:right]
    r, g, b = (p.old[zone][..., i] for i in range(3))
    kana = (b - r > 34) & (b < 236)
    mask[zone] = grow(kana, 3, 2)
    mask[142:158, 134:right] |= p.old[142:158, 134:right].max(2) < 246
    if name == "OPT64K.64K":
        mask[:, 222:] = False
        mask[138:148, 134:222] = grow(kana, 3, 2)[1:11]
    mask[:137] = False
    mask[top:158, 318:] = False
    inpaint(p.rgb, mask, 5)
    return p.save()


def glow(name, data, lines):
    """The Abel card: black slanted letters in a white glow on red smoke."""
    p = Picture(data)
    p.solid = True
    x, y, w, h = {"FLOGO.BGG": (110, 6, 306, 48), "FBGLOGO.BGG": (170, 30, 306, 48), "FBGURL.BGG": (170, 30, 306, 48)}[name]
    plain = member("FBG.BGG")
    base = Picture(plain).old
    dx, dy = struct.unpack_from("<2H", data, 8)
    bx, by = struct.unpack_from("<2H", plain, 8)
    under = base[dy - by + y:dy - by + y + h, dx - bx + x:dx - bx + x + w]
    if under.shape != (h, w, 3):
        raise ValueError(f"{name}: FBG.BGG does not cover the card")
    lettering = grow(np.abs(p.old[y:y + h, x:x + w] - under).max(2) > 9, 2, 1)
    p.rgb[y:y + h, x:x + w][lettering] = under[lettering]
    cover = np.zeros((h, w))
    place(cover, line_mask(lines[0], SLANT, 22, width=w - 40, stretch=1.7), w / 2, (h - 22) // 2)
    halo = np.clip(cv2.GaussianBlur(cover, (0, 0), 7, 3.5) * 2.4 - 0.05, 0, 0.92)
    p.blend(halo, (250, 240, 240), (x, y))
    p.blend(cover, (0, 0, 0), (x, y))
    return p.save()


KINDS = {f.__name__: f for f in (card, credit, places, sysmenu, flat, board, keys, typed, logo, glow)}


# --- members -------------------------------------------------------------------------------------------------------

@functools.lru_cache(None)
def index():
    return {name.upper(): (sector, size) for _, name, sector, size in cdimg.entries()}


def member(name):
    sector, size = index()[name]
    with cdimg.IMG.open("rb") as f:
        f.seek(sector * cdimg.SECTOR)
        data = f.read(size)
    return sdlz.decompress(data) if data[:4] == b"!SD!" else data


@functools.lru_cache(None)
def spec():
    rows = [line.split("\t") for line in SPEC.read_text(encoding="utf-8").splitlines()[1:] if line]
    if bad := [r for r in rows if len(r) != 3]:
        raise ValueError(f"gfx/text.tsv: three columns needed: {bad}")
    return {name: (kind, text) for name, kind, text in rows}


def edit(name, data):
    kind, text = spec().get(name.upper(), ("keep", ""))
    return data if kind == "keep" else KINDS[kind](name.upper(), data, text.split("|"))


def captions_by_movie():
    """{movie: [(start, end, Japanese, [English rows])]}; ValueError on a caption that is empty, late or overlaps the last."""
    movies = {}
    for line in (ROOT / "gfx/movies.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        name, start, end, japanese, english = line.split("\t")[:5]  # speaker and box: tools/movie.py
        rows, before = movies.setdefault(name, []), movies[name][-1][1] if movies.get(name) else 0
        if not before <= float(start) < float(end) or not english.strip():
            raise ValueError(f"bad caption: {line!r}")
        rows.append((float(start), float(end), japanese, english.split("|")))
    return movies


def check():
    """Names from the survey's first two tables that gfx/text.tsv says nothing about."""
    text = (ROOT / "docs/re/graphics.md").read_text(encoding="utf-8").split("## Already English")[0]
    wanted = set()
    for row in re.findall(r"^\| (`.*?) \|", text, re.M):
        tokens = re.findall(r"`([^`]+)`", row)
        ends = [t for t in tokens if t.startswith(".")]
        for t in tokens:
            if t.startswith("S01_"):
                wanted |= {n for n in index() if n.endswith(".STF")}
            elif not t.startswith((".", "S22")):
                wanted.add(t if "." in t else t + ends[-1])
    problems = [f"{n}: in the survey, not in gfx/text.tsv" for n in sorted(wanted - set(spec()))]
    problems += [f"{n}: not on the disc" for n in sorted(set(spec()) - set(index()))]
    for name, (kind, text) in spec().items():
        if name in index() and kind != "keep":
            old = member(name)
            if edit(name, old) == old:
                problems.append(f"{name}: unchanged")
        if not text.strip():
            problems.append(f"{name}: no text or reason")
    survey = (ROOT / "docs/re/graphics.md").read_text(encoding="utf-8").split("## Burned into movies")[1]
    import movie
    captions = captions_by_movie()
    problems += movie.problems()
    problems +=[f"{m}: no captions in gfx/movies.tsv" for m in re.findall(r"^\| `(MOV\w+)` \|", survey, re.M) if m not in captions]
    kept = sum(kind == "keep" for kind, _ in spec().values())
    print("\n".join(problems) or f"graphics: {len(spec()) - kept} images redrawn, {kept} kept as they are, "
                                 f"{sum(map(len, captions.values()))} captions for {len(captions)} movies")
    return not problems


def main(argv):
    if argv == ["--check"]:
        return 0 if check() else 1
    for folder in ("en", "pair"):
        (ROOT / "work/gfx" / folder).mkdir(parents=True, exist_ok=True)
    for name in argv or [n for n, (kind, _) in spec().items() if kind != "keep"]:
        old = member(name)
        a, b = (tim.image(tim.find(d)[0]) for d in (old, edit(name, old)))
        b.save(ROOT / "work/gfx/en" / f"{name}.png")
        pair = Image.new("RGB", (max(a.width, b.width), a.height + b.height + 4), (160, 0, 160))
        pair.paste(a, (0, 0))
        pair.paste(b, (0, a.height + 4))
        pair.save(ROOT / "work/gfx/pair" / f"{name}.png")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
