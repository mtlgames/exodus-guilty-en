"""Phase 7's check (docs/status.json): build the English disc and prove what is in it.

- Every file, CD.IMG member and EXE byte outside the allowed places is the original's.
- Every EXE write is in build/writes.txt (tools/audit.py) and holds what was logged (tools/romdiff.py --writes).
- Every script, changed or not, is exactly the original with the English of script/ in its pool, and draws without
  splitting a word or leaving its box, on every path (tools/fit.py).
- Every EXE string's pointers lead to its expected bytes.
- No Japanese is left in the EXE or the text pools (jp_left.py; each accepted run has its reason).
- Then the repo checks, the English width gate, the polish list, the graphics list and a smoke boot.

Usage (repo root): python -X utf8 tools/insert_check.py
"""
import filecmp
import struct
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

import audit
import build
import cdimg
import english_boxes
import exe_text
import fit
import font
import gfx
import insert
import markers
import movie
import scjm
import sdlz
import wrap
from skill import SKILL

ROOT = build.ROOT
BASE = exe_text.BASE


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
    spans += [(a - movie.EXE_BASE, a - movie.EXE_BASE + n) for a, n in (movie.CODE, *movie.DEAD, font.OLD_FONT)]
    spans += audit.hook_ranges()
    allowed = bytearray(len(original))
    for start, end in spans:
        allowed[start:end] = b"\1" * (end - start)
    return allowed


def members(tree, exe):
    with (tree / cdimg.IMG.name).open("rb") as img:
        for _, name, sector, size in cdimg.entries(exe):
            img.seek(sector * cdimg.SECTOR)
            yield name, img.read(size)


def half_cells(japanese):
    """Japanese text for fit.walk: two letters for each full-width character, control codes kept."""
    return fit.TOKEN.sub(lambda m: m[0] if m[1] or unicodedata.east_asian_width(m[2]) not in "WFA" else "##", japanese)


def script_problems(name, original, built, english):
    """original, built: one decompressed script. name: "C580.SBN"."""
    want = english.script(name[:-4], original)
    x, y = scjm.Script(original), scjm.Script(built)
    problems = []
    # header: size, names and tail move with the pool; code, symbols and names stay
    if (x.data[:4] != y.data[:4] or x.data[8:20] != y.data[8:20] or x.data[28:x.text_start] != y.data[28:y.text_start]
            or x.names() != y.names() or x.data[x.tail_start:] != y.data[y.tail_start:]):
        problems.append(f"{name}: changed outside its text pool")
    got, expected = ([text for _, text in s.texts()] for s in (y, scjm.Script(want)))
    wrong = [i for i, (a, b) in enumerate(zip(got, expected)) if a != b]
    if len(got) != len(expected) or wrong:
        problems.append(f"{name}: {len(wrong)} of {len(expected)} strings are not the expected English"
                        + (f", first {wrong[0]}: {got[wrong[0]][:40]!r}" if wrong else ""))
    elif built != want:
        problems.append(f"{name}: not byte for byte the expected script")
    else:
        found = fit.walk(y, [text.decode("cp932") for text in got])
        # SELECT, the developers' test menu, never clears its pages: the Japanese runs out of the box at the same records
        japanese = [half_cells(t.decode("cp932")) for _, t in x.texts()] if found else []
        original_too = {i for i, bad in fit.walk(x, japanese, lambda _: wrap.OLD_CELL).items()
                        if "below the box" in bad} if found else set()
        for index in sorted(found.keys() - original_too):
            problems.append(f"{name[:-4]}_{index:04d}: {', '.join(sorted(found[index]))}")
    return problems


def pointer_problems(original, built, english):
    """(problems, {EXE_xxxxx: [(slot, target file offset)]}) from reading every reference of the built EXE."""
    refs = exe_text.references(original)
    problems, targets = [], {}
    for row in insert.read("EXE"):
        want = english.expected(row) + b"\0"
        for ref in refs[row["offset"]]:
            slots = [int(x, 16) for x in ref.split("+")]
            if len(slots) == 1:
                address, = struct.unpack_from("<I", built, slots[0])
            else:
                high, low = slots
                # the instructions themselves stay; only their immediates move
                if any(built[at + 2:at + 4] != original[at + 2:at + 4] for at in slots):
                    problems.append(f"{row['id']}: the lui/addiu pair {ref} is no longer that pair")
                    continue
                address = (struct.unpack_from("<H", built, high)[0] << 16) + struct.unpack_from("<h", built, low)[0]
            at = address - BASE
            if not any(start <= at < end for start, end, _ in exe_text.BLOCKS):
                problems.append(f"{row['id']}: pointer {ref} leads outside the text blocks ({address:#x})")
            elif built[at:at + len(want)] != want:
                problems.append(f"{row['id']}: pointer {ref} finds {built[at:at + len(want)]!r}, not {want!r}")
            else:
                targets.setdefault(row["id"], []).append((slots[-1], at))
    return problems, targets


def compare(old, new):
    """(problems, {script name: built decompressed script}, pointer targets) of the original and English trees."""
    names = lambda tree: {p.relative_to(tree).as_posix() for p in tree.rglob("*") if p.is_file()}
    if names(old) != names(new):
        return [f"files differ: {sorted(names(old) ^ names(new))}"], {}, {}
    problems = [f"{name}: changed" for name in sorted(names(old) - {cdimg.EXE.name, cdimg.IMG.name})
                if not filecmp.cmp(old / name, new / name, shallow=False)]
    original, built = (old / cdimg.EXE.name).read_bytes(), (new / cdimg.EXE.name).read_bytes()
    if len(original) != len(built):
        return problems + ["EXE size changed"], {}, {}
    allowed = allowed_exe(original)
    stray = [i for i, (a, b) in enumerate(zip(original, built)) if a != b and not allowed[i]]
    if stray:
        problems.append(f"EXE: {len(stray)} bytes written outside the allowed ranges, first at {stray[0]:#x}")
    english = insert.English(original)
    bad, targets = pointer_problems(original, built, english)
    problems += bad
    drawn = {name for name, (kind, _) in gfx.spec().items() if kind != "keep"}
    changed, images, scripts = 0, 0, {}
    for (name, a), (other, b) in zip(members(old, original), members(new, built), strict=True):
        if name != other:
            problems.append(f"CD.IMG order: {name} / {other}")
        if name.upper().endswith(".SBN"):
            scripts[name] = sdlz.decompress(b)
            problems += script_problems(name, sdlz.decompress(a), scripts[name], english)
            changed += a != b
        elif a == b:
            continue
        elif name.upper() in drawn:
            images += 1
        else:
            problems.append(f"{name}: changed, and is neither a script nor a redrawn image")
    if images != len(drawn):
        problems.append(f"{images} images changed, gfx/text.tsv redraws {len(drawn)}")
    print(f"compared: {len(scripts)} scripts ({changed} changed), {images} images changed, "
          f"{sum(map(len, targets.values()))} EXE references read")
    return problems, scripts, targets


def jp_left(path, known, *options):
    """Run the skill's scanner; known: {offset: reason}. Returns its report when it finds something."""
    listed = path.with_suffix(".known")
    listed.write_text("".join(f"{at:X} {why}\n" for at, why in sorted(known.items())), encoding="utf-8")
    done = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/jp_left.py"), str(path), "--sjis",
                           "--known", str(listed), *options], capture_output=True, text=True, encoding="utf-8")
    return "" if done.returncode == 0 else f"{path.name}: {done.stdout[-3000:]}{done.stderr[-1000:]}"


def japanese_left(folder, original, built, scripts, targets):
    """Problems from scanning the built EXE and every text pool."""
    rows = {r["id"]: r for r in insert.read("EXE")}
    exe = folder / "exe.bin"
    exe.write_bytes(built)
    keys = {at: "password keyboard: a two-byte tile index the board art draws as a Latin letter, never text"
            for at in range(insert.KEYBOARD, insert.KEYBOARD + 2 * insert.KEY_CELLS, 2)
            if built[at:at + 2] == original[at:at + 2]}
    problems = [jp_left(exe, keys)]
    # what the pointers reach, down to two kanji (names, places); full-width Latin reads as kanji one byte off
    slots = folder / "exe.slots"
    slots.write_text("".join(f"{slot:X} {at:X}\n" for found in targets.values() for slot, at in found), "ascii")
    latin = {}
    for key, found in targets.items():
        if rows[key]["box"] in insert.FULL_WIDTH or rows[key]["offset"] == insert.TITLE_FORMAT:
            for _, at in found:
                text = built[at:built.index(0, at)].decode("cp932")
                if all(c == "\u3000" or "\uff01" <= c <= "\uff5e" or c in "%s" for c in text):
                    for i in range(at, built.index(0, at)):
                        latin[i] = f"{key}: full-width Latin for the memory card title ({text})"
    problems.append(jp_left(exe, latin, "--slots", str(slots), "--kanji-runs", "--min", "2"))
    english = insert.English(original)
    pool, answers = bytearray(), {}
    for name, data in scripts.items():
        for row, (_, text) in zip(insert.read(name[:-4]), scjm.Script(data).texts(), strict=True):
            source = english.owners[row.get("ref", row["id"])]
            word = row.get("en") or source.get("en")
            if source["box"] == "answer" and text == insert.password(word, original):
                answers[len(pool)] = f"{row['id']}: password answer {word} as keyboard tile indices, compared, not drawn"
            pool += text + b"\0"
    pools = folder / "pools.bin"
    pools.write_bytes(pool)
    problems.append(jp_left(pools, answers, "--kanji-runs", "--min", "2"))
    return [p for p in problems if p]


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
        problems, scripts, targets = compare(old, new)
        if problems:
            print("\n".join(problems[:60]))
            raise SystemExit(f"FAIL: {len(problems)} problems on the English disc")
        original, built = cdimg.EXE.read_bytes(), (new / cdimg.EXE.name).read_bytes()
        run("tools/romdiff.py", str(cdimg.EXE), str(new / cdimg.EXE.name), "--writes", str(audit.WRITES))
        if problems := japanese_left(Path(folder), original, built, scripts, targets):
            print("\n".join(problems))
            raise SystemExit("FAIL: Japanese left on the English disc")
        print("jp_left: EXE and text pools clean")
        english_boxes.export(original, built, scripts, targets)
    run("tools/check.py")
    run("tools/polish.py", "--open")
    run("tools/gfx.py", "--check")
    run("tools/skillrun.py", "emu.py", "build/exodus_en.cue", "--out", "work/qa/smoke", "--route",
        "tools/routes/boot.txt", "--smoke")
    run("tools/screens.py", "save", "confirm", "retry", "status", "place")
    run("tools/skillrun.py", "boxes.py", str(english_boxes.OUT), "docs/boxes_en.tsv")
    print("phase 7 check: OK")


if __name__ == "__main__":
    main()
