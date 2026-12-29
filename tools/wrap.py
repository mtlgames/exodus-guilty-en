"""Fit authored English to the game's text boxes (docs/re/text-renderer.md, docs/boxes_en.tsv).

script/*.json holds paragraphs: pages separated by \\c exactly as in the Japanese, no line breaks except before a second
speaker on the same page. fit() makes the lines the printer needs, and splits a page that is too long into several,
repeating the [Speaker] label and the highlight state. The build calls encode() on the result. Widths are pixels of the
text font (tools/font.py).

    python -X utf8 tools/wrap.py "[Ales] text\\c"      show the boxes a line makes
"""
import json
import re
import sys
from pathlib import Path

import font

ROOT = Path(__file__).resolve().parents[1]
CODE = r"\\(?:b[01]|i\d{1,2}|w\d{2}|\$\d{1,3}|[cnsh])"
TOKEN = re.compile(CODE + r"|\{lf\}")
LABEL = re.compile(r"((?:\\b[01])*)\[([^\]\\]+)\] ?")
WIDTH = 500  # pixels in a row; the printer wraps by itself on reaching it, so a line break there would skip a row
ROWS = {"dialogue": 3, "book": 10, "option": 3, "card": 3, "inventory": 3, "map": 3}
BOOK_GLYPHS = 240  # letters on a book page (the scene leaves this many sprites); spaces count, though they take none
VARIABLE = "000"  # \$N at its widest
OLD_CELL = 10  # the pixels a leading space stood for when the text was written
ITEM_TABLE = 0x63438  # EXE offset, 8 bytes per item number: translated name, official English name
SPLIT_MIN = 60  # don't end a page early at a sentence shorter than this
REST_MIN = 20  # nor leave less than this on the last page when it starts in the middle of a sentence

_items = None


def widest_items():
    """{item number: the wider of its two names}: the option screen picks the column."""
    global _items
    if _items is None:
        rows = {r["id"]: r for r in json.loads((ROOT / "script/EXE.json").read_text(encoding="utf-8"))}
        _items = {}
        for r in rows.values():
            if r["box"] == "item":
                slot = next(int(p, 16) for p in r["ptr"] if "+" not in p and int(p, 16) >= ITEM_TABLE)
                _items[(slot - ITEM_TABLE) // 8] = max(r.get("en") or "M" * 13, rows[r["pair"]]["jp"], key=font.width)
        if sorted(_items) != list(range(40)):
            raise ValueError("item name table")
    return _items


def shown(text):
    """text as on screen: item names and numbers at their widest, other codes gone."""
    def value(m):
        code = m[0]
        if code.startswith("\\i"):
            return widest_items().get(int(code[2:]), "M" * 13)
        return VARIABLE if code.startswith("\\$") else ""
    return TOKEN.sub(value, text)


def width(text):
    return font.width(shown(text))


def pad(pixels):
    """The spaces nearest to this many pixels."""
    return " " * round(max(0, pixels) / font.advance(" "))


def indent(line):
    """A book line that starts with spaces: a title is centred, a longer line keeps its indent."""
    body = line.lstrip(" ")
    spaces = len(line) - len(body)
    if spaces < 2:
        return line
    return pad((WIDTH - width(body)) / 2 if width(body) < WIDTH else spaces * OLD_CELL) + body


def centre(text):
    """A list with stored rows ("a{lf}b{lf}"): every row centred on the longest."""
    rows = [r.strip(" ") for r in text.split("{lf}")]
    longest = max(map(width, rows))
    return "{lf}".join(pad((longest - width(r)) / 2) + r if r else r for r in rows)


def rows_of(text):
    """One hard line of text as wrapped rows."""
    rows, cur = [], ""
    words = text.lstrip(" ").split(" ")
    words[0] = " " * (len(text) - len(text.lstrip(" "))) + words[0]  # leading spaces centre a book title: keep them
    for word in words:
        new = f"{cur} {word}" if cur else word
        if cur and width(new) >= WIDTH:
            rows.append(cur)
            new = word
        cur = new
    return rows + [cur]


def layout(text):
    return [r for line in text.split("\\n") for r in rows_of(line)]


def fits(text, box):
    rows = layout(text)
    return len(rows) <= ROWS[box] and (box != "book" or len(shown("".join(rows))) <= BOOK_GLYPHS)


def cut(words, box, head):
    """How many words the next page takes: all it can hold, back to a sentence or clause end when that costs no page."""
    n = 1
    while n < len(words) and fits(head + " ".join(words[:n + 1]), box):
        n += 1
    if n == len(words):
        return n
    for ends in (".!?", ",;:-"):
        for k in range(n, 0, -1):
            tail = shown(words[k - 1]).rstrip("\"')")
            if (tail[-1:] in ends if tail else False) and len(shown(" ".join(words[:k]))) >= SPLIT_MIN \
                    and pages_needed(words[k:], box, head) <= pages_needed(words[n:], box, head):
                return k
    # no good end: at least do not leave the last page a stray word ("...hamburgers for" / "life.")
    while n > 1 and len(shown(" ".join(words[n:]))) < REST_MIN and pages_needed(words[n - 1:], box, head) == 1:
        n -= 1
    return n


def pages_needed(words, box, head):
    count = 0
    while words:
        n = 1
        while n < len(words) and fits(head + " ".join(words[:n + 1]), box):
            n += 1
        words = words[n:]
        count += 1
    return count


def split_page(page, box):
    """[page, ..] that each fit the box. A page with two speakers is split between them first."""
    if fits(page, box):
        return [page]
    if "\\n" in page:
        done, cur = [], ""
        for line in page.split("\\n"):
            new = f"{cur}\\n{line}" if cur else line
            if cur and not fits(new, box):
                done += split_page(cur, box)
                new = line
            cur = new
        return done + split_page(cur, box)
    m = LABEL.match(page)
    head = f"[{m[2]}] " if m else ""
    first, body = (m[1], page[m.end():]) if m else ("", page)
    words, out = body.split(" "), []
    while words:
        n = cut(words, box, head)
        out.append(" ".join(words[:n]))
        words = words[n:]
    # carry the highlight over the breaks made here
    state, done = "\\b1" if first.endswith("b1") else "", []
    for i, part in enumerate(out):
        opened = (first if i == 0 else state) + head + part
        for code in re.findall(r"\\b([01])", part):
            state = "\\b1" if code == "1" else ""
        done.append(opened + ("\\b0" if state and i + 1 < len(out) else ""))
    return done


def fit(text, box):
    """The authored paragraph text as the printer needs it: \\n at each row end, \\c at each page end."""
    if "{lf}" in text:
        return centre(text)
    if box not in ROWS:
        return text
    parts = text.split("\\c")
    out = []
    for part in parts:
        page = "\\n".join(map(indent, part.rstrip(" ").split("\\n"))) if box == "book" else part.strip(" ")
        split = split_page(page, box) if part else [""]
        out.append("\\c".join("\\n".join(layout(p)) for p in split))
    # A string without a page end shares its page with the next one: a space at either end of an entry separates them.
    joined = " " if parts[-1].endswith(" ") else ""
    before = " " if box == "dialogue" and parts[0].startswith(" ") else ""
    return before + "\\c".join(out) + joined


def pages(text, box):
    return [p.split("\\n") for p in fit(text, box).split("\\c") if p]


def digits(text):
    """A digit right after \\b0/\\b1/\\iN/\\$N would join the code's number: move the space or break before it past it."""
    text = re.sub(r"( |\\n)(\\b[01])(?=\d)", r"\2\1", text)
    if m := re.search(r"\\(?:b[01]|i\d{1,2}+|w\d{2})\d", text):
        raise ValueError(f"digit right after a code, put a space before the code: {text[max(0, m.start() - 20):m.end() + 9]!r}")
    return text


def encode(text, box):
    """Bytes for the text pool."""
    return digits(fit(text, box)).replace("{lf}", "\n").encode("ascii")


if __name__ == "__main__":
    for number, page in enumerate(pages(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "dialogue"), 1):
        print(f"--- page {number}")
        for row in page:
            print(f"{width(row):3} {row}")
