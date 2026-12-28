"""Stress saves: full memory cards that show every place picture and the largest play times on the game's load screen.

Each save holds one place name per hero (block offsets 0x214, 0x238, 0x25C, 36 bytes each) and the play times
(u32 seconds, 0x208 on). A card with more than seven saves stops the original game too ("DO NOT FREE MEMBLOCK ANY
MORE"), so 59 names take three cards of seven, the longest names side by side. The base card is the save
tools/screens.py makes in the game: run that first.

Usage (repo root, after tools/build.py and tools/screens.py save): python -X utf8 tools/stress.py
Cards: work/saves/stress_<n>.mcd. Shots: work/qa/stress/<n>/; sheets: work/qa/sheets/save/card<n>.png, which list the
saves top to bottom. No --debugger: with it the card check crawls.
"""
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy
from PIL import Image

import cdimg
import insert

ROOT = cdimg.ROOT
sys.path.insert(0, str(ROOT / "tools/debug"))
import save as savefile  # noqa: E402

BASE = ROOT / "work/qa/screens/save/memcard1.mcd"
OUT = ROOT / "work/qa/stress"
SHEETS = ROOT / "work/qa/sheets/save"
TABLE, COUNT, SAVES = 0x68910, 59, 7
NAMES, TIMES = (0x214, 0x238, 0x25C), (0x208, 0x20C, 0x210)
START, STEP = 5600, 60  # first frame of the walk down the list, frames per save


def places():
    """[English name] by picture number."""
    by_slot = {int(p, 16): r["en"] for r in insert.read("EXE") for p in r["ptr"]
               if r["box"] in ("location", "era_status") and "+" not in p}
    return [by_slot[TABLE + 4 * i] for i in range(COUNT)]


def card(names):
    """A memory card whose saves hold these names, three each."""
    base = bytearray(BASE.read_bytes())
    at = savefile.save_block(base)
    entry, block = bytes(base[128:256]), bytes(base[at:at + savefile.BLOCK])
    for n in range(SAVES):
        data = bytearray(block)
        for k, off in enumerate(NAMES):
            name = names[(3 * n + k) % len(names)].encode("ascii")
            data[off:off + 36] = name.ljust(36, b"\0")
        for k, off in enumerate(TIMES):
            seconds = (99 * 3600 + 59 * 60 + 59, 0, 60 * (n + 1))[(n + k) % 3]
            data[off:off + 4] = seconds.to_bytes(4, "little")
        total = savefile.checksum(bytes(data))
        data[savefile.SUM_AT:savefile.SUM_AT + 8] = (total ^ 0xFFFFFFFF).to_bytes(4, "little") + total.to_bytes(4, "little")
        frame = bytearray(entry)
        frame[10:30] = f"BISLPS-01721FILE{n}".encode().ljust(20, b"\0")
        frame[127] = 0
        for x in frame[:127]:
            frame[127] ^= x
        base[128 * (n + 1):128 * (n + 2)] = frame
        base[savefile.BLOCK * (n + 1):savefile.BLOCK * (n + 2)] = data
    return bytes(base)


def run(n, names):
    folder = OUT / str(n)
    if folder.exists():
        shutil.rmtree(folder)  # this script's own earlier run
    path = ROOT / f"work/saves/stress_{n}.mcd"
    path.write_bytes(card(names))
    route = f"2100 -;6 circle;200 -;6 circle;200 -;6 circle;{START - 2518} -;" + f"6 down;{STEP - 6} -;" * (SAVES - 1) + "20 -"
    shots = [START + STEP * i - 4 for i in range(SAVES)]
    code = subprocess.run([sys.executable, "-X", "utf8", "tools/skillrun.py", "emu.py", "build/exodus_en.cue", "--out", str(folder),
                           "--sav", str(path), "--route-str", route, "--shots", ",".join(map(str, shots))],
                          cwd=ROOT, stdout=subprocess.DEVNULL).returncode
    if code:
        return [f"card {n}: emulator exit {code}"]
    SHEETS.mkdir(parents=True, exist_ok=True)
    pictures = [Image.open(folder / f"f{s:06d}.png").convert("RGB") for s in shots]
    out = Image.new("RGB", (1284, 484 * 4))
    for i, im in enumerate(pictures):
        out.paste(im.resize((640, 480), Image.NEAREST), (i % 2 * 644, i // 2 * 484))
    out.save(SHEETS / f"card{n}.png")
    # the selected save sits in the bright band: its panel must be the load list's yellow
    dark = [s for s, im in zip(shots, pictures) if (numpy.asarray(im)[100, 60:560, :2].mean() < 150)]
    return [f"card {n}: no save list at frame {s}" for s in dark]


if __name__ == "__main__":
    order = sorted(places(), key=len, reverse=True)
    size = 3 * SAVES
    with ThreadPoolExecutor(3) as pool:
        problems = sum(pool.map(run, (1, 2, 3), (order[:size], order[size:2 * size], order[2 * size:])), [])
    print(*problems or [f"{len(order)} place names on 3 cards"], sep="\n")
    sys.exit(bool(problems))
