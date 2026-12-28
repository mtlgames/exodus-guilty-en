"""PS1 TIM images inside the game's files (bare, after a 16-byte "TISP" header, or concatenated).

Usage: python -X utf8 tools/tim.py SRCDIR OUTDIR EXT...   render every TIM found in SRCDIR/*.EXT to PNG
"""
import pathlib
import struct
import sys


def find(data):
    """[(offset, bpp, clut rows or None, width, height, pixel bytes)] for every well-formed TIM in data."""
    out, pos = [], 0
    while (pos := data.find(b"\x10\0\0\0", pos)) >= 0:
        tim = parse(data, pos)
        if tim:
            out.append(tim[0])
            pos = tim[1]
        else:
            pos += 4
    return out


def parse(data, pos):
    if pos + 20 > len(data):
        return None
    flags = struct.unpack_from("<I", data, pos + 4)[0]
    if flags not in (0, 1, 2, 3, 8, 9):
        return None
    bpp = (4, 8, 16, 24)[flags & 3]
    at, clut = pos + 8, None
    if flags & 8:
        length, _, _, w, h = struct.unpack_from("<IHHHH", data, at)
        if length != 12 + w * h * 2 or not w or not h or at + length > len(data):
            return None
        colors = struct.unpack_from(f"<{w * h}H", data, at + 12)
        clut = [colors[i * w:(i + 1) * w] for i in range(h)]
        at += length
    if at + 12 > len(data):
        return None
    length, _, _, w, h = struct.unpack_from("<IHHHH", data, at)
    if length != 12 + w * h * 2 or not w or not h or at + length > len(data):
        return None
    width = w * 16 // bpp
    return (pos, bpp, clut, width, h, data[at + 12:at + length]), at + length


def image(tim, row=0):
    from PIL import Image

    _, bpp, clut, width, height, px = tim
    stride = len(px) // height

    def rgb(c):
        return ((c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3)

    if bpp == 16:
        pixels = [rgb(c) for c in struct.unpack(f"<{width * height}H", px)]
    elif bpp == 24:
        pixels = [tuple(px[y * stride + x * 3:y * stride + x * 3 + 3]) for y in range(height) for x in range(width)]
    else:
        if clut:
            pal = [rgb(c) for c in clut[row]]
        else:
            step = 255 // ((1 << bpp) - 1)
            pal = [(i * step,) * 3 for i in range(1 << bpp)]
        pal += [(255, 0, 255)] * (256 - len(pal))
        if bpp == 8:
            pixels = [pal[b] for b in px]
        else:
            pixels = [pal[n] for b in px for n in (b & 15, b >> 4)]
    img = Image.new("RGB", (width, height))
    img.putdata(pixels)
    return img


def main(argv):
    src, dst = pathlib.Path(argv[0]), pathlib.Path(argv[1])
    dst.mkdir(parents=True, exist_ok=True)
    count = 0
    for ext in argv[2:]:
        for path in sorted(src.glob(f"*.{ext}")):
            for i, tim in enumerate(find(path.read_bytes())):
                image(tim).save(dst / f"{path.name}.{i:02d}.png")
                count += 1
    print(count, "images ->", dst)


if __name__ == "__main__":
    main(sys.argv[1:])
