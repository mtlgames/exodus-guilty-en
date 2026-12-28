"""Shoot everything that is not dialogue: title cards, credits, place labels, system messages, items, puzzles, menus.

Each case is its own cold boot (tools/debug/stills.lua, itemring.lua, warp.lua) and its own sheet, id by id the same on
the Japanese disc (--jp), so a reviewer sees both. Usage (repo root, after tools/build.py):
    python -X utf8 tools/pictures.py [CASE ..] [--jp]
Shots: work/qa/cover/pic-<case>/ (Japanese: work/qa/pic-jp/<case>/). Sheets: work/qa/sheets/pic/<case>_<n>.png
(Japanese: work/qa/sheets_jp/pic/). Exit 1 when a case fails or a shot is missing or black.
"""
import re
import shutil
import subprocess
import sys

import numpy
from PIL import Image

import cdimg
import insert
import markers
import scjm
import viewer
import wrap
from skill import SCRIPTS, SKILL

ROOT = cdimg.ROOT
JP = "--jp" in sys.argv
DISC = "rom/Exodus Guilty (Japan).cue" if JP else "build/exodus_en.cue"
RUNS = ROOT / ("work/qa/pic-jp" if JP else "work/qa/cover")
SHEETS = ROOT / ("work/qa/sheets_jp/pic" if JP else "work/qa/sheets/pic")
SHOW, WAIT, RESTORE = 0x51, 0x5D, 0x50  # ops: show a card, wait n frames, show the background again
CARDS = {"A_START": "A010B", "A140": "A140C", "A170": "A170C", "A410": "A410B", "A197": "A420B", "A460": "A540B",
         "A040": "A620B", "C110": "C070B", "C490": "C490D"}
CREDITS = (0x9E8, 0xDB2, 240)  # in C990: the whole roll, shot at each page's long wait
YEAR = (0x84, 0xAC, 300)  # in B_START: the G0005B card, from its background on (it draws over nothing else)
WAIT_OP ="5d02{:02x}00"
MESSAGES = ("card", "option", "map", "inventory")
LOG = 6  # rows on the message log's screen (tools/asm/patches.asm)
NEWGAME ="2100 -;6 down;30 -;6 circle;700 -"
# plain routes: name -> (route, frames to shoot)
ROUTES = {
    "boot": ("2300 -", range(60, 2300, 90)),
    "title": ("2100 -" + ";6 down;40 -" * 3, (2090, 2140, 2186, 2232)),
    "option": ("2100 -;6 down;30 -;6 down;30 -;6 circle;200 -" + ";6 down;44 -" * 6, [2375 + 50 * i for i in range(7)]),
    "heroes": (NEWGAME + ";6 right;94 -" * 4, [2840 + 100 * i for i in range(5)]),
}


def script(name):
    return scjm.Script((ROOT / "work/dec" / f"{name}.SBN").read_bytes())


def card(name, picture):
    """(from, to, shortest wait shot): the script's own code from the card to the background's return."""
    s = script(name)
    names = [n.decode().upper() for _, n in s.names()]
    code = list(s.code())
    first = next(i for i, (_, (op, _, args, _)) in enumerate(code) if op == SHOW and names[args[0][1]] == picture)
    return code[first][0], next(p for p, (op, *_) in code[first:] if op == RESTORE), 60


def waits(sbn, native):
    """The names stills.lua gives this range's shots."""
    return [f"page{p:04x}" for p, (op, _, args, _) in sbn.code()
            if native[0] <= p < native[1] and op == WAIT and args[0][1] >= native[2]]


def exe_strings(boxes):
    return [r for r in insert.read("EXE") if r["box"] in boxes and (JP or r.get("en"))]


def address(disc, row):
    return disc.address(row["offset"]) if disc else row["offset"] - 0x800 + 0x80010000


def labels(disc):
    rows = []
    for r in exe_strings(("location", "era_status")):
        rows += [("6e020000", 0, address(disc, r), ""), (WAIT_OP.format(40), 34, 0, r["id"])]
    return rows


def messages(disc):
    rows = []
    for r in exe_strings(MESSAGES):
        if r["id"] != "EXE_02844":  # the two-line slot menu: a list, not a message
            rows += [("3b020000", 0, address(disc, r), ""), ("3b020000", 0, 1, r["id"])]
    return rows


def log_rows():
    """The LOG consecutive rows of one script that need the most sprites: letters, not spaces."""
    best = (0, [])
    for f in sorted((ROOT / "script").glob("*.json")):
        if f.stem in ("EXE", "data"):
            continue
        rows = []
        for r in insert.read(f.stem):
            if r.get("box") == "dialogue" and r.get("en"):
                text = re.sub(r"\\i\d+", "X" * 14, wrap.fit(r["en"], "dialogue"))
                text = re.sub(r"\\c|\\n", "\n", text)
                rows += [x for x in re.sub(r"\\[a-z]\d*|\\\$\d+", "", text).split("\n") if x.strip()]
        for i in range(len(rows) - LOG + 1):
            best = max(best, (sum(len(x.replace(" ", "")) for x in rows[i:i + LOG]), rows[i:i + LOG]))
    print(f"fullest log screen: {best[0]} letters")
    path = ROOT / "work/qa/log_rows.lua"
    path.write_text("return {\n" + "".join(f"[==[{x}]==],\n" for x in best[1]) + "}\n", encoding="ascii")
    return path.relative_to(ROOT).as_posix()


def answers():
    """[(password instruction, word)] of C005, which asks every riddle: each word its instruction accepts, once."""
    rows, out = insert.read("C005"), {}
    texts = {r["id"]: r.get("en") for n in ("B010", "C005") for r in insert.read(n)}
    sbn = script("C005")
    for pos, (op, _, args, following) in sbn.code():
        if op == 0x86:
            for a in args:
                row = rows[a[1]]
                out.setdefault(texts[row.get("ref", row["id"])], sbn.data[pos:following].hex())
    return [(op, word) for word, op in out.items()]


def cases(disc):
    """{case: (scene, script or None, list rows or a native range, extra emulator arguments)}"""
    out = {f"card_{p.lower()}": (n.lower(), script(n), card(n, p), []) for n, p in CARDS.items()}
    out["card_g0005b"] = ("b_start", script("B_START"), YEAR, [])
    out["credits"] = ("c990", script("C990"), CREDITS, [])
    out["labels"] = ("b010", script("B010"), labels(disc), [])
    out["messages"] = ("a020", script("A020"), messages(disc), [])
    out["sumpuzzle"] = ("b469", script("B469"), [("920a01000500", 0, 0, "")],
                        ["--script", "tools/debug/sumpuzzle.lua"])
    if not JP:  # MOUNTAIN, the longest answer: C005_0029
        out["password"] = ("c005", script("C005"), [("860002001d001e00", 0, 0, "")], [
            "--script", "tools/debug/password.lua", "--var", "BOARD={14,16,23,15,21,0,9,15,100}"])
        out["answers"] = ("c005", script("C005"), [(op, 0, 0, "") for op, _ in answers()], [
            "--script", "tools/debug/password.lua", "--var", "BOARD={%s}" % ",".join(
                ",".join(map(str, [markers.CELLS[ord(c) - 65] for c in word] + [100])) for _, word in answers())])
    for column in (0, 1):
        for part, owned, count in (("a", "0,1", 16), ("b", "2,4", 24)):
            out[f"items{column}{part}"] = ("menu_items", None, [], [
                "--script", "tools/debug/itemring.lua", "--var", f"RING={count}", "--var", f"NAMES={column}",
                "--var", f"OWNED={{{owned}}}"])
    for name in ("menu_system", "menu_items", "menu_map", "menu_log"):
        out[name] = (name, None, [], [])
    if not JP:
        out["log"] = ("menu_log", None, [], ["--script", "tools/debug/worstlog.lua", "--var", f"LOG_ROWS='{log_rows()}'"])
    out.update({name: (None, None, [], []) for name in ROUTES})
    return out


def run(name, case):
    scene, sbn, rows, extra = case
    folder = RUNS / (name if JP else f"pic-{name}")
    if folder.exists():
        shutil.rmtree(folder)  # this script's own earlier run
    folder.mkdir(parents=True)
    command = [sys.executable, "-X", "utf8", f"{SKILL}/scripts/emu.py", DISC, "--out", str(folder)]
    if name in ROUTES:
        route, shots = ROUTES[name]
        command += ["--route-str", route, "--shots", ",".join(map(str, shots))]
    else:
        frames = 7000 if name == "sumpuzzle" else 12000 + sum(int(r[0][4:6], 16) + 256 * int(r[0][6:8], 16)
                                                              for r in rows if isinstance(r, tuple) and r[0].startswith("5d02"))
        command += ["--frames", str(frames), "--debugger", *extra, "--script", "tools/debug/warp.lua",
                    "--script", "tools/probes/boxes.lua", "--var", f"SCENE='{scene}'", "--var", "ANY_SIZE=true"]
    names = []
    if isinstance(rows, tuple):
        names = waits(sbn, rows)
        command[command.index("--frames") + 1] = "30000"
        command += ["--script", "tools/debug/stills.lua", "--var", "HOLD=1", "--var", "VIEW=1", "--var",
                    f"VIEW_END={sbn.code_end}"]
        for key, value in zip(("NATIVE_FROM", "NATIVE_TO", "NATIVE_WAIT"), rows):
            command += ["--var", f"{key}={value}"]
        rows = []
    elif rows:
        names = [r[3] for r in rows if r[1] or r[2] == 1]
        (folder / "list.lua").write_text("return {\n" + "".join(
            f'{{"{raw}",{after},{pointer},"{shot}"}},\n' for raw, after, pointer, shot in rows) + "}\n", encoding="ascii")
        command += ["--script", "tools/debug/stills.lua", "--var", "HOLD=1", "--var", "VIEW=1", "--var",
                    f"VIEW_END={sbn.code_end}", "--var", f"VIEW_LIST='{(folder / 'list.lua').relative_to(ROOT).as_posix()}'"]
    with (folder / "emu.log").open("wb") as log:
        code = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT).returncode
    if code:
        print(f"{name}: emulator exit {code}: {(folder / 'emu.log').read_text('utf8', 'replace')[-300:]}")
        return code
    return report(name, folder, rows, names)


def report(name, folder, rows, want):
    text = (folder / "log.txt").read_text("utf8")
    shots = [folder / f"{n}.png" for n in want] if want else sorted(folder.glob("f0*.png")) or sorted(folder.glob("item*.png")) \
        or [folder / "final.png"]
    problems = [p.name for p in shots if not p.exists()]
    for p in shots:
        if p.exists() and name != "boot" and numpy.asarray(Image.open(p).convert("L")).std() < 4:
            problems.append(f"{p.name} is blank")
    if "sprite pool exhausted" in text:
        problems.append("the sprites ran out: letters are missing")
    if name == "password" and not re.search(r"^\d+ answer 1$", text, re.M):
        problems.append("MOUNTAIN was not accepted")
    if name == "answers" and (got := re.findall(r"^\d+ answer (\d)$", text, re.M)) != ["1"] * len(answers()):
        problems.append(f"typed {[w for _, w in answers()]}, accepted {got}")
    if want and "STILLS done" not in text and name != "sumpuzzle":
        problems.append("the list did not finish")
    if not JP:
        count_shown(folder, rows, text)
    pictures = [p for p in shots if p.exists()]
    for old in SHEETS.glob(f"{name}_*.png"):
        old.unlink()
    crop = {"labels": (300, 0, 640, 120), "messages": (0, 140, 640, 240)}.get(name)
    per = {"labels": 32, "messages": 16}.get(name, 8)
    for page in range(0, len(pictures), per):
        sheet(pictures[page:page + per], crop, SHEETS / f"{name}_{page // per + 1:02d}.png", 4 if name == "labels" else 2)
    print(f"{name}: {len(pictures)} shots" + "".join(f"\n  {p}" for p in problems))
    return bool(problems)


def sheet(pictures, crop, out, columns):
    tiles = []
    for p in pictures:
        with Image.open(p) as im:
            im = im.convert("RGB").crop(crop) if crop else im.convert("RGB")
            tall = im.width > 400 or crop  # 640-wide modes have half-height lines
            tiles.append(im.resize((im.width, im.height * 2), Image.NEAREST) if tall and im.height <= 256 else im.copy())
    w, h = max(t.width for t in tiles) + 4, max(t.height for t in tiles) + 4
    page = Image.new("RGB", (w * min(columns, len(tiles)), h * -(-len(tiles) // columns)), (255, 0, 255))
    for i, t in enumerate(tiles):
        page.paste(t, (i % columns * w, i // columns * h))
    page.save(out)


def count_shown(folder, rows, text):
    """Add the TEXT lines (tools/viewer.py numbers) of the EXE strings this run printed: by pointer, or by the probe's log."""
    addresses = {r[2] for r in rows if r[2] > 1} | {int(a, 16) for a in re.findall(r"^\d+ print ([0-9a-f]+) ", text, re.M)}
    with (folder / "log.txt").open("a", encoding="utf8") as log:
        log.writelines(f"\n{line}" for line in text_lines(DISC_FILES, addresses))


def text_lines(disc, addresses, offsets=()):
    """textcover.py's lines for the EXE strings at these addresses (equal strings share one) or original offsets."""
    numbers = viewer.numbers()
    return [f"TEXT {numbers[r['id']]:x}" for r in insert.read("EXE") if r["id"] in numbers
            and (r["offset"] in offsets or r["offset"] in disc.refs and disc.address(r["offset"]) in addresses)]


DISC_FILES = None


def main(argv):
    global DISC_FILES
    sys.path.append(SCRIPTS)
    from pool import run_pool
    if not JP:
        import screens
        DISC_FILES = screens.Disc()
    todo = cases(DISC_FILES)
    names = [a for a in argv if not a.startswith("--")] or list(todo)
    SHEETS.mkdir(parents=True, exist_ok=True)
    results = run_pool(names, lambda n: run(n, todo[n]), workers=6, retries=0)
    failed = [n for n, r in results.items() if r != "ok"]
    print(f"{len(names)} cases, {len(failed)} failed", *failed)
    return bool(failed)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
