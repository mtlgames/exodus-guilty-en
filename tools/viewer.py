"""Show every scenario string of the English disc in the game's own box, check each page's pixels, and make the sheets.

One cold boot per script that owns text (tools/debug/viewer.lua). A record without a page end is followed by the records
the script prints after it, so shared rows look as in play. Every page is compared with the page script/ says it
should be, glyph by glyph against the disc's own font (the picture behind the text is the same in every shot).

Usage (repo root, after tools/build.py): python -X utf8 tools/viewer.py [SCENE ..] [--force]
Runs: work/qa/cover/view-<scene>/ (log.txt with the TEXT lines, result.txt). Sheets: work/qa/sheets/text/<scene>_<n>.png.
Finished scenes are skipped until their strings or the code change. Exit 1 on any failed scene or wrong page.
"""
import functools
import hashlib
import re
import shutil
import struct
import subprocess
import sys

import numpy
from PIL import Image

import cdimg
import exe_text
import fit
import font
import insert
import scjm
import wrap
from skill import SCRIPTS, SKILL

sys.path.append(SCRIPTS)
ROOT = cdimg.ROOT
KEEP = "--keep" in sys.argv
COVER = ROOT / "work/qa/cover"
LOGS = ROOT / "work/qa/viewer-logs"
MARGIN = 6
STRAY = 12  # changed pixels outside every glyph that a page may have
SHEETS = ROOT / "work/qa/sheets/text"
CODE = ["tools/debug/viewer.lua", "tools/debug/warp.lua", "tools/viewer.py", "tools/wrap.py", "tools/fit.py",
        "tools/font.py", "fonts/dialogue.txt"]
LEFT, TOP, PITCH = 66, {"dialogue": 162, "book": 32}, 18
CROP = {"dialogue": (44, 150, 592, 224), "book": (44, 24, 592, 224), "menu": (0, 0, 640, 240)}
COLUMNS, SHEET_ROWS = 3, {"dialogue": 13, "book": 4, "menu": 4}
JUMP, CHOICE, LABEL = 1, 0x67, 0x6E
WAIT = ("3b020000", "wait")
TOKEN = re.compile(r"\\(b[01]|i\d{1,2}|w\d{2}|\$\d{1,3}|[cnsh])|(.)", re.S)


def numbers():
    """{canonical record id: number logged by the probes}: every string that has English, scripts and EXE."""
    owners = insert.English(cdimg.EXE.read_bytes()).owners
    return {key: n for n, key in enumerate(sorted(k for k, r in owners.items() if r.get("en")), 1)}


class Pages:
    """The printer's screen, for the expected pages. cells: {(row, x in pixels): (character, highlighted)}."""

    def __init__(self):
        self.done = []
        self.clear()

    def clear(self):
        self.cells, self.row, self.x, self.light, self.unknown = {}, 0, 0, False, False

    def put(self, text):
        for c in text:
            if c != " ":
                self.cells[self.row, self.x] = c, self.light
            self.x += font.advance(c)
            if self.x >= wrap.WIDTH:
                self.row, self.x = self.row + 1, 0

    def print(self, text, items):
        for m in TOKEN.finditer(text):
            code = m[1]
            if code is None:
                self.put(m[2])
            elif code == "n":
                self.row, self.x = self.row + 1, 0
            elif code in "cs":
                self.done.append((dict(self.cells), self.unknown))
                if code == "c":
                    light = self.light
                    self.clear()
                    self.light = light
            elif code == "h":
                self.clear()
            elif code[0] == "b":
                self.light = code == "b1"
            elif code[0] == "i":
                self.put(items[int(code[1:])])
            elif code[0] == "$":
                self.unknown = True  # a number only the running game knows


def item_names():
    rows = {r["id"]: r for r in insert.read("EXE")}
    names = {}
    for r in rows.values():
        if r["box"] == "item":
            slot = next(int(p, 16) for p in r["ptr"] if "+" not in p and int(p, 16) >= wrap.ITEM_TABLE)
            names[(slot - wrap.ITEM_TABLE) // 8] = r["en"]
    return names


class Scene:
    def __init__(self, name, owners, count):
        self.name = name.lower()
        self.script = scjm.Script((ROOT / "work/dec" / (name + ".SBN")).read_bytes())
        self.rows = insert.read(name)
        self.owner = [r.get("ref", r["id"]) for r in self.rows]
        self.box = [owners[o]["box"] for o in self.owner]
        self.text = [wrap.digits(wrap.fit(r.get("en") or owners[o].get("en") or owners[o]["jp"], b)) if b in wrap.ROWS else ""
                     for r, o, b in zip(self.rows, self.owner, self.box)]
        self.count = count
        self.code = dict(self.script.code())
        self.labels = {args[0][1]: self.script.data[pos:following].hex()
                       for pos, (op, _, args, following) in self.code.items() if op == LABEL}

    def after(self, pos):
        """The next printing instruction the script reaches from pos without a decision, as (position, instruction)."""
        for _ in range(60):
            op, types, args, following = self.code[pos]
            pos = self.script.code_start + 2 * args[0][1] if op == JUMP and types == 2 else following
            if pos not in self.code:
                return None
            if self.code[pos][0] in (*fit.TEXT_OPS, CHOICE):
                return pos
        return None

    def programs(self):
        """[[(record index or None, hex bytes, kind, position)]]: runs of instructions that begin and end on a clear box."""
        own = [i for i, r in enumerate(self.rows) if r["id"] == self.owner[i]]
        first = {}
        for pos, (op, _, args, _) in self.code.items():
            if op in fit.TEXT_OPS or op == CHOICE:
                for a in args:
                    first.setdefault(a[1], pos)
        todo = [i for i in own if self.box[i] in ("dialogue", "book", "choice") and self.text[i] != "" or self.box[i] == "choice"]
        opened = [i for i in todo if self.box[i] != "choice" and not self.closed(i)]
        seen, out, menus = set(), [], []
        for i in opened + todo:
            pos = first[i]
            if pos in seen:
                continue
            run = []
            while pos is not None and pos not in {p for *_, p in run} and len(run) < 14:
                op, _, args, following = self.code[pos]
                raw = self.script.data[pos:following].hex()
                seen.add(pos)
                if op == CHOICE:
                    (version, texts), *more = menu_passes(bytes.fromhex(raw))
                    run.append((texts[0], version.hex(), "menu", pos))
                    if len(run) > 1:  # a choice leaves the open page on screen
                        run.append((None, *WAIT, 0))
                    menus += [[(t[0], v.hex(), "menu", pos)] for v, t in more]
                    break
                index = args[0][1]
                run.append((index, raw, "text", pos))
                if self.closed(index):
                    break
                pos = self.after(pos)
            else:
                run.append((None, *WAIT, 0))
            out.append(run)
        out += menus
        for i in own:  # the script's own place labels, last: 0x8F brings the hidden label back
            if self.box[i] == "location" and i in self.labels:
                out.append([(None, "8f00", "show", 0), (i, self.labels[i], "label", 0), (None, "5d022800", "pause", 0)])
        return out

    def closed(self, index):
        page = Pages()
        page.print(self.text[index], [""] * 40)
        return not page.cells and (page.row, page.x) == (0, 0)


def menu_passes(raw):
    """[(instruction, [text indices on screen])]: a choice instruction (bytes) in the versions that together show every answer.

    It holds a counted list of answers, then one more counted list per answer, its submenu. An answer is four u16: text
    index, then 0x24, a flag and the value the flag needs, or three zeros when it is always there. Answers with opposite
    values never meet in the game, so there is a pass per value; the viewer opens the submenu of the first answer on
    screen only, so there is a pass per submenu, without the answers above its own."""
    words = list(struct.unpack(f"<{len(raw) // 2}H", raw))
    at, lists = 1, []

    def read():
        nonlocal at
        count, at = words[at], at + 1
        lists.append([tuple(words[at + 4 * i:at + 4 * i + 4]) for i in range(count)])
        at += 4 * count
    read()
    for _ in lists[0]:
        read()
    if at != len(words):
        raise ValueError(f"not a choice list: {raw.hex()}")
    values = sorted({a[3] for x in lists for a in x if a[1]}) or [0]
    openers = [k for k, sub in enumerate(lists[1:]) if sub]
    out = []
    for value in values:
        for first in sorted({0, *openers}):
            new, shown = [words[0]], []
            for n, answers in enumerate(lists):
                new.append(len(answers))
                for k, (text, kind, flag, need) in enumerate(answers):
                    there = (not kind or need == value) and (n > 0 or k >= first)
                    new += [text, 0, 0, 0] if there else [text, 0x24, flag or 0x2001, 1]  # the warp's flags are all 0
                    if there:
                        shown.append((n, k, text))
            top = min((k for n, k, _ in shown if n == 0), default=None)
            texts = [t for n, k, t in shown if n in (0, top + 1)] if top is not None else []
            version = struct.pack(f"<{len(new)}H", *new)
            if texts and version not in [v for v, _ in out]:
                out.append((version, texts))
    return out


def letters(exe):
    """{character: ink mask}, read back from the built program's own font table and data (tools/font.py)."""
    out = {}
    for i, char in enumerate(map(chr, range(font.FIRST, font.LAST + 1))):
        entry, = struct.unpack_from("<I", exe, font.OLD_FONT[0] - exe_text.BASE + 4 * i)
        at = (entry & 0xFFFFFF | 0x80000000) - exe_text.BASE
        if entry >> 24 != font.advance(char) or exe[at:at + len(font.data(char))] != font.data(char):
            raise SystemExit(f"the disc's {char!r} is not the one in {font.FILE.name}: build again")
        out[char] = numpy.array(font.bitmap(char), bool)
    return out


def area(box):
    """The part of the screen that holds this box's text, as crop bounds. Text starts MARGIN pixels inside it."""
    return (LEFT - MARGIN, TOP[box] - MARGIN, LEFT + wrap.WIDTH + MARGIN,
            min(240, TOP[box] + PITCH * wrap.ROWS[box] + MARGIN))


@functools.lru_cache(None)
def halo(raw, shape):
    """The pixels a letter explains: its ink and one pixel around it, in a mask one pixel larger on every side."""
    ink = numpy.frombuffer(raw, bool).reshape(shape)
    out = numpy.zeros((shape[0] + 2, shape[1] + 2), bool)
    for dy in range(3):
        for dx in range(3):
            out[dy:dy + shape[0], dx:dx + shape[1]] |= ink
    return out


def difference(shot, empty, cells, glyphs):
    """The cells of this page whose ink is not on screen, and the count of changed pixels no glyph explains.
    shot, empty: brightness of area(box), with text and without."""
    changed = numpy.abs(shot - empty) > 40
    inked = changed | (shot > 150)
    near = numpy.zeros(changed.shape, bool)
    bad = []
    for (row, left), (char, _) in cells.items():
        x, y, glyph = MARGIN + left, MARGIN + PITCH * row, glyphs[char]
        spot = inked[y:y + glyph.shape[0], x:x + glyph.shape[1]]
        if spot.shape != glyph.shape or not spot[glyph].all():
            bad.append((row, left, char))
        around = near[y - 1:y + glyph.shape[0] + 1, x - 1:x + glyph.shape[1] + 1]
        around |= halo(glyph.tobytes(), glyph.shape)[:around.shape[0], :around.shape[1]]
    return bad, int((changed & ~near).sum())


def label_drawn(path, text, glyphs):
    """Is this place label on the screen's top row, right-aligned at x 560, every letter whole?"""
    if not path.exists() or not text:
        return False
    ink = numpy.asarray(Image.open(path).convert("L")) > 150
    x = 560 - font.width(text)
    for char in text:
        glyph = glyphs[char]
        if not ink[20:35, x:x + glyph.shape[1]][glyph].all():
            return False
        x += font.advance(char)
    return True


def key(scene, programs):
    h = hashlib.sha1(repr([(p, [scene.text[i] for i, *_ in p if i is not None]) for p in programs]).encode())
    for name in CODE:
        h.update((ROOT / name).read_bytes())
    # (The script on the disc is this text: tools/insert_check.py.)
    h.update(program())
    return h.hexdigest()


def program():
    """The built program (renderer, font, item names) without the sectors and sizes of its file index, which move with
    any text edit."""
    exe = bytearray((ROOT / "work/qa/disc" / cdimg.EXE.name).read_bytes())
    for off, *_ in cdimg.entries(exe):
        exe[off + 16:off + cdimg.REC] = bytes(cdimg.REC - 16)
    return bytes(exe)


def sheet(name, shots, box):
    """Three crops a row, lines doubled to the TV's shape, a thin gap between."""
    per = COLUMNS * SHEET_ROWS[box]
    x0, y0, x1, y1 = CROP[box]
    w, h = x1 - x0 + 4, (y1 - y0) * 2 + 4
    for page in range(0, len(shots), per):
        part = shots[page:page + per]
        out = Image.new("RGB", (w * min(COLUMNS, len(part)), h * -(-len(part) // COLUMNS)), (255, 0, 255))
        for i, path in enumerate(part):
            with Image.open(path) as im:
                tile = im.convert("RGB").crop((x0, y0, x1, y1)).resize((x1 - x0, 2 * (y1 - y0)), Image.NEAREST)
            out.paste(tile, (i % COLUMNS * w, i // COLUMNS * h))
        out.save(SHEETS / f"{name}_{box}_{page // per + 1:02d}.png")


def check(scene, programs, folder, items, glyphs):
    """(problems, {box: [shots]}) of a finished run."""
    flat = [step for p in programs for step in p]
    log = (folder / "log.txt").read_text("utf8")
    if "VIEW done" not in log:
        return ["the viewer did not reach the end of its list"], {}
    taken = {}
    for shot, at in re.findall(r"^PAGE (\d+) (\d+) ", log, re.M):
        taken.setdefault(int(at), []).append(folder / f"p{int(shot):04d}.png")
    problems, shots, pages = [], {"dialogue": [], "book": [], "menu": []}, Pages()
    problems += [f"list position {n}: the sprites ran out" for n in sorted(set(re.findall(r"^SPRITES exhausted at (\d+)", log, re.M)))]
    waiting = []  # (record id, box, shot, cells)
    for at, (index, _, kind, _) in enumerate(flat, 1):
        got = taken.get(at, [])
        if kind == "menu":
            shots["menu"] += got
            if not got:
                problems.append(f"{scene.rows[index]['id']}: the menu was never shot")
            continue
        if kind in ("show", "label", "pause"):
            if kind == "label" and not label_drawn(folder / f"label{at:04d}.png", scene.rows[index]["en"], glyphs):
                problems.append(f"{scene.rows[index]['id']}: the place label is not on screen")
            continue
        pages.done = []
        pages.print(scene.text[index] if index is not None else r"\s\h", items)
        if index is not None:
            last = index
        box = scene.box[last]
        if len(got) != len(pages.done):
            problems.append(f"{scene.rows[last]['id']}: {len(got)} pages on screen, {len(pages.done)} in script/")
        for path, (cells, unknown) in zip(got, pages.done):
            shots[box].append(path)
            waiting.append((scene.rows[last]["id"], box, path, cells, unknown))
    for box in ("dialogue", "book"):
        mine = [w for w in waiting if w[1] == box]
        if not mine:
            continue
        images = [numpy.asarray(Image.open(w[2]).convert("L").crop(area(box))).astype(numpy.int16) for w in mine]
        # the box without text: each pixel's darkest value over the pages (text is the brightest thing in it)
        empty = functools.reduce(numpy.minimum, images)
        for (rid, _, path, cells, unknown), image in zip(mine, images):
            bad, extra = difference(image, empty, cells, glyphs)
            if not unknown and (bad or extra > STRAY):
                problems.append(f"{rid}: {path.name} differs from script/: missing {bad[:4]}, {extra} stray pixels")
    return problems, shots


def run(name, recheck):
    """One script in this process: play its list (or take the last run's shots), check them, make the sheets."""
    exe = (ROOT / "work/qa/disc" / cdimg.EXE.name).read_bytes()
    owners = insert.English(cdimg.EXE.read_bytes()).owners
    count = numbers()
    scene = Scene(name, owners, count)
    programs = scene.programs()
    if not programs:
        return 0
    folder = COVER / f"view-{scene.name}"
    if not recheck and (code := play(scene, programs, folder)):
        return code
    return report(scene, programs, folder, item_names(), letters(exe))


def play(scene, programs, folder):
    count, owners = scene.count, scene.owner
    if folder.exists():
        shutil.rmtree(folder)  # this script's own earlier run
    folder.mkdir(parents=True)
    lines = []
    for p in programs:
        for index, raw, kind, _ in p:
            number = count.get(owners[index], 0) if index is not None else 0
            lines.append(f'{{{number},"{raw}","{kind}"}},')
    (folder / "list.lua").write_text("return {\n" + "\n".join(lines) + "\n}\n", encoding="ascii")
    pages = sum(scene.text[i].count("\\c") + 2 for p in programs for i, *_ in p if i is not None)
    frames = 14000 + 40 * pages
    command = [sys.executable, "-X", "utf8", f"{SKILL}/scripts/emu.py", str(ROOT / "build/exodus_en.cue"), "--out", str(folder),
               "--frames", str(frames), "--debugger", "--script", "tools/debug/warp.lua", "--script", "tools/debug/viewer.lua",
               "--var", f"SCENE='{scene.name}'", "--var", "ANY_SIZE=true", "--var", "HOLD=1", "--var", "VIEW=1",
               "--var", "ITEMS_ALL=1", "--var", f"VIEW_END={scene.script.code_end}",
               "--var", f"VIEW_LIST='{(folder / 'list.lua').relative_to(ROOT).as_posix()}'"]
    with (folder / "emu.log").open("wb") as log:
        code = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT).returncode
    if code:
        print(f"{scene.name}: emulator exit {code}: {(folder / 'emu.log').read_text('utf8', 'replace')[-300:]}")
        return code
    # menus: the list's own numbers for every answer that was on screen
    with (folder / "log.txt").open("a", encoding="utf8") as log:
        for p in programs:
            for _, raw, kind, pos in p:
                if kind == "menu":
                    for text in dict(menu_passes(scene.script.data[pos:scene.code[pos][3]]))[bytes.fromhex(raw)]:
                        log.write(f"TEXT {count[owners[text]]:x}\n")
    return 0


def report(scene, programs, folder, items, glyphs):
    problems, shots = check(scene, programs, folder, items, glyphs)
    (folder / "result.txt").write_text("\n".join(problems) or "ok", encoding="utf8")
    for old in SHEETS.glob(f"{scene.name}_*.png"):
        old.unlink()
    for box in CROP:
        if shots.get(box):
            sheet(scene.name, shots[box], box)
    if not KEEP:  # 150 KB each, 20,000 pages: only the shots a problem names stay
        named = " ".join(problems)
        for box in ("dialogue", "book"):
            for path in shots.get(box, []):
                if path.name not in named:
                    path.unlink()
    print(f"{scene.name}: {sum(map(len, shots.values()))} shots, {len(problems)} problems", *problems[:6], sep="\n  ")
    return 1 if problems else 0


def main(argv):
    if "--one" in argv:
        return run(argv[argv.index("--one") + 1], "--recheck" in argv)
    from pool import run_cmd, run_pool
    import screens
    screens.Disc()  # unpack the built disc when it is new
    force = "--force" in argv or "--recheck" in argv
    wanted = [a.upper() for a in argv if not a.startswith("--")]
    owners = insert.English(cdimg.EXE.read_bytes()).owners
    count = numbers()
    names = wanted or sorted(p.stem for p in (ROOT / "script").glob("*.json") if p.stem not in ("EXE", "data"))
    SHEETS.mkdir(parents=True, exist_ok=True)
    COVER.mkdir(parents=True, exist_ok=True)
    (COVER / "strings.tsv").write_text("".join(f"{k}\t{n:x}\n" for k, n in count.items()), encoding="utf8")
    keys = {}
    for n in names:
        s = Scene(n, owners, count)
        keys[n] = key(s, s.programs())
    LOGS.mkdir(parents=True, exist_ok=True)

    def one(name):
        log = LOGS / f"{name}.txt"
        code = run_cmd([sys.executable, "-X", "utf8", __file__, "--one", name, *(a for a in argv if a in ("--recheck", "--keep"))],
                       log, 900)  # time spent queued for a machine-wide emulator slot counts here
        print(log.read_text("utf8", "replace").strip() or f"{name}: exit {code}", flush=True)
        return code

    results = run_pool(names, one, workers=6, retries=0, key=None if force else keys.get, marker=lambda n: COVER / f"view-{n.lower()}" / "done")
    failed = [n for n, r in results.items() if r.startswith("FAIL")]
    print(f"{len(names)} scripts, {len(failed)} failed", *failed)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
