"""Measure the white text of every centred box in the tour's shots (part of tools/qa_check.py).

Usage (repo root, after tools/qa_tour.py): python -X utf8 tools/centred.py [-v]
Centred text sits around x 320. A row moves by whole 10-pixel letter cells, and a letter leaves up to 4 blank pixels
at its side, so a row passes when its left and right margins differ by 10 or less; no text fails. The selected row
(dark on a coloured bar) is not measured. Width is boxes.py's job: a full 48-letter description touches the frame,
as the Japanese disc's own 48-cell ones do.
"""
import sys

import cdimg
from skill import SCRIPTS

sys.path.append(SCRIPTS)
from inkbox import margins  # noqa: E402
from sheet import read_png  # noqa: E402

SHOTS, MENUS = cdimg.ROOT / "work/qa/cover", cdimg.ROOT / "work/qa/screens"
WHITE, CENTRE, TOLERANCE = (248, 248, 248), 320, 10
ITEM_WIDTH, ITEM_ROWS = 478, {"name": 181, "description": 199}
NO_TEXT = {("a", 7),("b", 18)}  # "Dummy No. 6" and "Book of Exodus" have no description on either disc
# menu shot: the width inside its frame and the y of each unselected row
BOXES = {"save/f002990.png": (160, [121]), "save/f006960.png": (130, [75, 112, 130, 148]), "save/f007350.png": (196, [121])}


def rows():
    """(name, shot, width, y) of each centred row."""
    for column in "01":
        for part, count in (("a", 16), ("b", 24)):
            for i in range(1, count + 1):
                shot = SHOTS / f"pic-items{column}{part}" / f"item{i:02d}.png"
                for what, y in ITEM_ROWS.items():
                    if what == "name" or (part, i) not in NO_TEXT:
                        yield f"items{column}{part} {i} {what}", shot, ITEM_WIDTH, y
    for name, (width, tops) in BOXES.items():
        for y in tops:
            yield f"{name} y {y}", MENUS / name, width, y


def main(argv):
    bad = count = 0
    for name, shot, width, y in rows():
        count += 1
        if not shot.exists():
            bad += 1
            print(f"{name}: no shot")
            continue
        _, _, bpp, pixels = read_png(str(shot))
        m = margins(pixels, bpp, (CENTRE - width // 2, y, width, 15), 60, ink=WHITE)
        wrong = m is None or abs(m[0] - m[1]) > TOLERANCE
        bad += wrong
        if wrong or "-v" in argv:
            print(f"{name}: " + ("no text" if m is None else f"left {m[0]}, right {m[1]}"))
    print(f"{count} centred rows, {bad} problems")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
