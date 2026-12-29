"""The English width gate's text: every string as the built disc draws it, control codes expanded.

tools/insert_check.py calls export() and runs the skill's boxes.py on it against docs/boxes_en.tsv (docs/boxes.tsv
measures the original printer, for the marker build). Widths in pixels are checked here with the font's own steps
(rows marked px there), widths in bytes by boxes.py. Page heights and the book's glyph limit are checked for scripts by
tools/fit.py (which carries the cursor between records) and here for the EXE's strings.

The memory card title is checked whole, with the longest era, name and play time put in.
"""
import re

import cdimg
import fit
import font
import insert
import markers
import scjm
import wrap

OUT = cdimg.ROOT / "work/qa/boxes_en/text.tsv"
BOXES = cdimg.ROOT / "docs/boxes_en.tsv"
SELF_WRAPPED = ("dialogue", "book", "option", "card", "inventory", "map")  # the text box, 500 px wide
TITLE_BYTES = 64 # the memory card's title field
LONGEST_TIME = "９９：５９"
# The card title's own fields are full-width in the English build: budgets and shot apart from the Japanese layout.
CARD = {"save_name": "card_name", "save_era": "card_era"}
# The disc's official English item names show in the item box (an option picks the column).
SAME_BOX = {"official": "item", **CARD}


def cells(text):
    return sum(1 if c.isascii() else 2 for c in text)


def limits():
    """{group: widest line in pixels}: the px rows of docs/boxes_en.tsv."""
    rows = [x.split("\t") for x in BOXES.read_text(encoding="utf-8").splitlines() if x and not x.startswith("#")]
    return {r[0]: int(r[2]) for r in rows if r[1] == "px"}


def too_wide(lines):
    """Problems: lines [(id, group, japanese, english as drawn)] wider than their box."""
    most = limits()
    return [f"{key}: {font.width(row)} px in the {most[group]} px of {group}: {row}" for key, group, _, en in lines
            if group in most for row in en.split(r"\n") if font.width(row) > most[group]]


def drawn(text, box):
    """text as screen rows joined by the two characters \\n. Raises when an EXE page does not fit."""
    if box in SELF_WRAPPED:
        _, rows, bad = fit.draw(fit.FRESH, text, box)
        return r"\n".join(rows), bad
    return wrap.shown(text.replace("{lf}", "\n")).rstrip("\n").replace("\n", r"\n"), set()


def title(fields):
    """The longest memory card title. fields: {box: [built strings]}."""
    era, name = (max(fields[box], key=cells) for box in ("save_era", "save_name"))
    return fields["title"][0] % (era, name, LONGEST_TIME), era, name


def export(original, built, scripts, targets):
    """scripts: {"C580.SBN": built decompressed script}; targets: insert_check.pointer_problems'."""
    owners = insert.English(original).owners
    lines, fields, problems, counted = [], {}, [], []

    def add(key, group, jp, en):
        lines.append((key, group, jp.replace("{lf}", r"\n").replace("\n", r"\n"), en))

    for name, data in scripts.items():
        for row, (_, text) in zip(insert.read(name[:-4]), scjm.Script(data).texts(), strict=True):
            source = owners[row.get("ref", row["id"])]
            box = source["box"]
            if box == "answer":
                continue
            add(row["id"], markers.group(row["id"], box), source["jp"], drawn(text.decode("cp932"), box)[0])
            if re.search(rb"\\\$", text):
                counted.append(lines[-1])
    for row in insert.read("EXE"):
        key, box = row["id"], row["box"]
        at = targets[key][0][1]
        text = built[at:built.index(0, at)].decode("cp932")
        if row["offset"] == insert.TITLE_FORMAT:
            fields.setdefault("title", []).append(text)
            continue
        fields.setdefault(box, []).append(text)
        en, bad = drawn(text, box)
        if bad:
            problems.append(f"{key}: {', '.join(sorted(bad))}")
        add(key, SAME_BOX.get(box, markers.group(key, box)), row["jp"], en)
    whole, *_ = title(fields)
    if len(whole.encode("cp932")) > TITLE_BYTES:
        problems.append(f"memory card title over {TITLE_BYTES} bytes: {whole}")
    add("EXE_02244", "card_title", next(r["jp"] for r in insert.read("EXE") if r["offset"] == insert.TITLE_FORMAT), whole)
    # text_width (tools/asm/font.asm) gives a number no width: it must not be in text the game measures
    problems += [f"{key}: a number in measured text" for key, group, _, en in counted if group not in SELF_WRAPPED]
    problems += too_wide(lines)
    if problems:
        raise SystemExit("\n".join(problems))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("#id\tgroup\tjp\ten\n" + "".join("\t".join(line) + "\n" for line in lines), encoding="utf-8")
    print(f"exported {len(lines)} strings as drawn, longest card title {whole} ({len(whole.encode('cp932'))} bytes)")
