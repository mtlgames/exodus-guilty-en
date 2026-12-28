"""Phase 7's check (docs/status.json): build the English disc, prove nothing outside the allowed places changed,
then run the repo checks, the polish list, the graphics list and a smoke boot.

Usage (repo root): python -X utf8 tools/insert_check.py
"""
import filecmp
import subprocess
import sys
import tempfile
from pathlib import Path

import build
import cdimg
import exe_text
import gfx
import insert
import movie
import scjm
import sdlz

ROOT = build.ROOT

# File offsets of SLPS_017.21 the build may write, besides the text blocks, their pointers and the dead code.
CODE_PATCHES = [(0x80022EB0, 28), (0x8003A4EC, 4), (0x80042E28, 4), (0x800399D0, 4), (0x80039744, 4)]
CODE_PATCHES += [(a, 4) for a in (
    0x80042EC4, 0x80042ECC, 0x80042ED0, 0x80042ED4, 0x80042EEC, 0x80042EF4, 0x80043310, 0x80042F98, 0x80042FA0,
    0x80042FA4, 0x80042FBC, 0x80042FCC, 0x80042FD4, 0x8004306C, 0x800430B0, 0x80042984, 0x80042988, 0x8004298C,
    0x800429F4, 0x80042A30, 0x80042A38, 0x80042A60, 0x80042A98, 0x80042AA0, 0x80042AC4, 0x80042B10, 0x80042B14)]


def unpack(folder, cue):
    build.run_tool(folder, "dumpsxiso", "-x", "tree", "-s", "layout.xml", cue)
    return Path(folder) / "tree"


def allowed_exe(original):
    spans = [(start, end) for start, end, _ in exe_text.BLOCKS]
    refs = exe_text.references(original)
    for start, end, *_ in exe_text.records(original):
        for ref in refs[start]:
            spans += [(int(x, 16), int(x, 16) + (4 if "+" not in ref else 2)) for x in ref.split("+")]
    index = cdimg.entries(original)
    spans.append((index[0][0], index[-1][0] + cdimg.REC))
    spans.append((insert.KEYBOARD, insert.KEYBOARD + 2 * insert.KEY_CELLS))
    spans += [(a - movie.EXE_BASE, a - movie.EXE_BASE + n) for a, n in (movie.CODE, *movie.DEAD, *CODE_PATCHES)]
    allowed = bytearray(len(original))
    for start, end in spans:
        allowed[start:end] = b"\1" * (end - start)
    return allowed


def members(tree, exe):
    with (tree / cdimg.IMG.name).open("rb") as img:
        for _, name, sector, size in cdimg.entries(exe):
            img.seek(sector * cdimg.SECTOR)
            yield name, img.read(size)


def compare(old, new):
    """[problem, ..] between the original and the English trees."""
    problems = []
    names = lambda tree: {p.relative_to(tree).as_posix() for p in tree.rglob("*") if p.is_file()}
    if names(old) != names(new):
        return [f"files differ: {sorted(names(old) ^ names(new))}"]
    for name in sorted(names(old) - {cdimg.EXE.name, cdimg.IMG.name}):
        if not filecmp.cmp(old / name, new / name, shallow=False):
            problems.append(f"{name}: changed")
    original, built = (old / cdimg.EXE.name).read_bytes(), (new / cdimg.EXE.name).read_bytes()
    if len(original) != len(built):
        return problems + ["EXE size changed"]
    allowed = allowed_exe(original)
    stray = [i for i, (a, b) in enumerate(zip(original, built)) if a != b and not allowed[i]]
    if stray:
        problems.append(f"EXE: {len(stray)} bytes written outside the allowed ranges, first at {stray[0]:#x}")
    drawn = {name for name, (kind, _) in gfx.spec().items() if kind != "keep"}
    changed = {"script": 0, "image": 0}
    for (name, a), (other, b) in zip(members(old, original), members(new, built), strict=True):
        if name != other:
            problems.append(f"CD.IMG order: {name} / {other}")
        if a == b:
            continue
        if name.upper().endswith(".SBN"):
            x, y = (scjm.Script(sdlz.decompress(d)) for d in (a, b))
            # header: size, names and tail move with the pool; code, symbols and names stay
            if (x.data[:4] != y.data[:4] or x.data[8:20] != y.data[8:20] or x.data[28:x.text_start] != y.data[28:y.text_start]
                    or x.names() != y.names() or x.data[x.tail_start:] != y.data[y.tail_start:]):
                problems.append(f"{name}: changed outside its text pool")
            changed["script"] += 1
        elif name.upper() in drawn:
            changed["image"] += 1
        else:
            problems.append(f"{name}: changed, and is neither a script nor a redrawn image")
    if changed["image"] != len(drawn):
        problems.append(f"{changed['image']} images changed, gfx/text.tsv redraws {len(drawn)}")
    print(f"compared: {changed['script']} scripts and {changed['image']} images changed")
    return problems


def run(*args):
    print(">", " ".join(map(str, args)), flush=True)
    if subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT).returncode:
        raise SystemExit(f"FAIL: {args[0]}")


def main():
    build.build()
    with tempfile.TemporaryDirectory(dir=ROOT / "work", prefix="check-") as folder:
        a, b = Path(folder) / "a", Path(folder) / "b"
        a.mkdir()
        b.mkdir()
        old = unpack(a, build.SOURCE.with_suffix(".cue"))
        new = unpack(b, build.OUTPUT.with_suffix(".cue"))
        cdimg.EXE, cdimg.IMG = old / cdimg.EXE.name, old / cdimg.IMG.name
        if problems := compare(old, new):
            print("\n".join(problems))
            raise SystemExit("FAIL: writes outside the allowed places")
    run("tools/check.py")
    run("tools/polish.py", "--open")
    run("tools/gfx.py", "--check")
    run("tools/skillrun.py", "emu.py", "build/exodus_en.cue", "--out", "work/qa/smoke", "--route",
        "tools/routes/boot.txt", "--smoke")
    print("phase 7 check: OK")


if __name__ == "__main__":
    main()
