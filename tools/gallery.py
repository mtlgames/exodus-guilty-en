"""Labelled thumbnail sheets of many images (needs Pillow), for graphics surveys.

Usage: python -X utf8 tools/gallery.py OUTPREFIX [--cols 6] [--rows 8] [--w 200] [--h 120] GLOB...
"""
import argparse
import glob
import os

from PIL import Image, ImageDraw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("globs", nargs="+")
    ap.add_argument("--cols", type=int, default=6)
    ap.add_argument("--rows", type=int, default=8)
    ap.add_argument("--w", type=int, default=200)
    ap.add_argument("--h", type=int, default=120)
    a = ap.parse_args()
    files = sorted(f for g in a.globs for f in glob.glob(g))
    per = a.cols * a.rows
    for page in range(0, len(files), per):
        sheet = Image.new("RGB", (a.cols * (a.w + 4), a.rows * (a.h + 14)), (60, 0, 60))
        draw = ImageDraw.Draw(sheet)
        for i, f in enumerate(files[page:page + per]):
            x, y = i % a.cols * (a.w + 4), i // a.cols * (a.h + 14)
            img = Image.open(f).convert("RGB")
            img.thumbnail((a.w, a.h))
            sheet.paste(img, (x, y + 12))
            draw.text((x, y), os.path.basename(f)[:32], fill=(255, 255, 255))
        sheet.save(f"{a.out}_{page // per:02d}.png")
    print(len(files), "images,", (len(files) + per - 1) // per, "sheets")


if __name__ == "__main__":
    main()
