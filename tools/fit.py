"""Draw the built English the way the printer does, carrying the cursor from record to record.

The dialogue and book printers keep their cursor until a clear (\\c, \\h) or a choice list, so a sentence built from
several records (or a record without a page end) shares rows with the next one. walk() follows every branch of a
script and reports each record that, on some path, splits a word, draws below the box, skips a row or passes the
book's glyph limit.
"""
import re

import wrap

WIDTH = 50  # the printer wraps by itself after this column
TOKEN = re.compile(r"\\(b[01]|i\d{1,2}|w\d{2}|\$\d{1,3}|[cnsh])|(.)", re.S)
TEXT_OPS = {0x3B: "dialogue", 0x6F: "book"}
CHOICE = 0x67
FRESH = (0, 0, False, False, 0)  # row, column, last cell inked, the printer just wrapped by itself, glyphs on the page


def draw(state, text, box):
    """(state after text, rows drawn, problems). rows: the text of each screen row this call added cells to."""
    row, col, ink, wrapped, glyphs = state
    rows, bad, page = {}, set(), 0
    for match in TOKEN.finditer(text):
        code = match[1]
        if code in ("c", "h"):
            page += 1
            row, col, ink, wrapped, glyphs = FRESH
            continue
        if code == "n" or match[2] == "\n":
            if wrapped:
                bad.add("skipped row")
            row, col, ink, wrapped = row + 1, 0, False, False
            continue
        if code is None:
            cells = match[2]
        elif code[0] == "i":
            cells = "M" * wrap.item_widths().get(int(code[1:]), 20)
        elif code[0] == "$":
            cells = "M" * wrap.VARIABLE
        else:
            continue
        for cell in cells:
            if cell != " ":
                if col == 0 and ink:
                    bad.add("split word")
                if row >= wrap.ROWS[box]:
                    bad.add("below the box")
            glyphs += 1
            if box == "book" and glyphs > wrap.BOOK_GLYPHS:
                bad.add("glyph limit")
            rows[page, row] = rows.get((page, row), "") + cell
            col, ink, wrapped = col + 1, cell != " ", False
            if col == WIDTH:
                row, col, wrapped = row + 1, 0, True
    state = min(row, 12), col, ink, wrapped, min(glyphs, wrap.BOOK_GLYPHS + 1)
    return state, list(rows.values()), bad


def walk(script, strings):
    """{text index: problems} over every path through script (scjm.Script) drawing strings (its pool, decoded)."""
    code = dict(script.code())
    found, seen, visited = {}, set(), set()
    for seed in [script.code_start, *code]:  # anything only another kind of jump reaches starts on a clear box
        if seed in visited:
            continue
        todo = [(seed, "dialogue", FRESH)]
        while todo:
            item = todo.pop()
            pos, box, state = item
            if item in seen or pos not in code:
                continue
            seen.add(item)
            visited.add(pos)
            op, types, args, following = code[pos]
            if op in TEXT_OPS and args:
                if TEXT_OPS[op] != box:
                    box, state = TEXT_OPS[op], FRESH
                state, _, bad = draw(state, strings[args[0][1]], box)
                if bad:
                    found.setdefault(args[0][1], set()).update(bad)
            elif op == CHOICE:
                state = FRESH
            if op in (1, 5) and types == 2:  # jump, conditional jump
                todo.append((script.code_start + 2 * args[0][1], box, state))
                if op == 1:
                    continue
            todo.append((following, box, state))
    return found
