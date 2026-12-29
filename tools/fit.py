"""Draw the built English the way the printer does, carrying the cursor from record to record.

The dialogue and book printers keep their cursor until a clear (\\c, \\h); a choice list does not clear the page. So a
sentence built from several records (or a record without a page end) shares rows with the next one. walk() follows every branch of a
script and reports each record that, on some path, splits a word, draws below or beside the box, skips a row or passes the
book's glyph limit.
"""
import re

import font
import wrap

TOKEN = re.compile(r"\\(b[01]|i\d{1,2}|w\d{2}|\$\d{1,3}|[cnsh])|(.)", re.S)
TEXT_OPS = {0x3B: "dialogue", 0x6F: "book"}
FRESH = (0, 0, False, False, 0)  # row, x, last letter inked, the printer just wrapped by itself, glyphs on the page


def draw(state, text, box, advance=font.advance):
    """(state after text, rows drawn, problems). rows: the text of each screen row this call added letters to.
    advance: a letter's step in pixels."""
    row, x, ink, wrapped, glyphs = state
    rows, bad, page = {}, set(), 0
    for match in TOKEN.finditer(text):
        code = match[1]
        if code in ("c", "h"):
            page += 1
            row, x, ink, wrapped, glyphs = FRESH
            continue
        if code == "n" or match[2] == "\n":
            if wrapped:
                bad.add("skipped row")
            row, x, ink, wrapped = row + 1, 0, False, False
            continue
        if code is None:
            letters = match[2]
        elif code[0] == "i":
            letters = wrap.widest_items().get(int(code[1:]), "M" * 13)
        elif code[0] == "$":
            letters = wrap.VARIABLE
        else:
            continue
        for letter in letters:
            step = advance(letter)
            if letter != " ":
                if x == 0 and ink:
                    bad.add("split word")
                if x + step > wrap.WIDTH:
                    bad.add("past the edge")
                if row >= wrap.ROWS[box]:
                    bad.add("below the box")
            glyphs += 1
            if box == "book" and glyphs > wrap.BOOK_GLYPHS:
                bad.add("glyph limit")
            rows[page, row] = rows.get((page, row), "") + letter
            x, ink, wrapped = x + step, letter != " ", False
            if x >= wrap.WIDTH:
                row, x, wrapped = row + 1, 0, True
    state = min(row, 12), x, ink, wrapped, min(glyphs, wrap.BOOK_GLYPHS + 1)
    return state, list(rows.values()), bad


def walk(script, strings, advance=font.advance):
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
                state, _, bad = draw(state, strings[args[0][1]], box, advance)
                if bad:
                    found.setdefault(args[0][1], set()).update(bad)
            if op in (1, 5) and types == 2:  # jump, conditional jump
                todo.append((script.code_start + 2 * args[0][1], box, state))
                if op == 1:
                    continue
            todo.append((following, box, state))
    return found
