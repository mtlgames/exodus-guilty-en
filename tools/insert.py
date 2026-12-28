"""Put the English in script/ and the redrawn graphics into the disc's files (used by tools/build.py).

Scripts: every SCJM string pool is rebuilt; an entry's "ref" shows its owner's English unless it has its own.
EXE: strings stay in their slot when they fit. A longer one moves into bytes the shorter English freed inside the
text blocks, and its pointers (words or lui+addiu pairs) follow. Code changes: tools/asm/patches.asm.
"""
import functools
import json
import struct

import audit
import cdimg
import exe_text
import gfx
import markers
import movie
import scjm
import wrap

ROOT = cdimg.ROOT
BASE = exe_text.BASE
KEYBOARD, KEY_CELLS = 0x68400, 102
BLANK_KEY, ACTION_KEYS = b"xx", (b"de", b"fx", b"ml", b"mr")
ANSWER_LIMIT = 8
TITLE_FORMAT = 0x2244  # memory card title, full-width: the BIOS card browser shows Shift-JIS
FULL_WIDTH = ("save_name", "save_era")
KEEP_JP = 0x2208  # the empty slot's row of dashes
SPRITES, BUFFER = 8 * 4, 20  # password screen: moved out of 0x801F4138..0x801F415F


@functools.lru_cache(None)
def read(name):
    return json.loads((ROOT / "script" / (name + ".json")).read_text(encoding="utf-8"))


def japanese(text):
    return text.replace("{lf}", "\n").encode("cp932")


def full_width(text):
    return "".join("\u3000" if c == " " else chr(ord(c) + 0xFEE0) if "!" <= c <= "~" else c
                   for c in text).encode("cp932")


def password(word, exe):
    if not 1 <= len(word) <= ANSWER_LIMIT or not word.isascii() or not word.isalpha() or not word.isupper():
        raise ValueError(f"password answer {word!r}")
    keys = exe[KEYBOARD:KEYBOARD + 2 * KEY_CELLS]
    cells = [markers.CELLS[ord(c) - 65] for c in word]
    return b"".join(keys[2 * i:2 * i + 2] for i in cells)


class English:
    def __init__(self, exe):
        self.original = bytes(exe)
        self.owners = {r["id"]: r for f in sorted((ROOT / "script").glob("*.json"))
                       if f.stem != "data" for r in read(f.stem) if "jp" in r}
        # A place name is compared byte for byte with the EXE's copy (save screen picture): the EXE's English wins.
        self.places = {r["jp"]: r["en"] for r in read("EXE") if r["box"] in ("location", "era_status")}

    def script(self, name, raw):
        s = scjm.Script(raw)
        strings = []
        for row, (off, jp) in zip(read(name), s.texts(), strict=True):
            src = self.owners[row.get("ref", row["id"])]
            if row["offset"] != off + s.text_start or japanese(src["jp"]).replace(b"\n", b"{lf}") != jp.replace(b"\n", b"{lf}"):
                raise ValueError(f"{row['id']}: script/ does not match the disc")
            en, box = row.get("en") or src.get("en"), src["box"]
            if box in ("location", "era_status"):
                en = self.places.get(src["jp"], en)
            if not en:
                if not jp.isascii():
                    raise ValueError(f"{row['id']}: no English")
                strings.append(jp)
            elif box == "answer":
                strings.append(password(en, self.original))
            else:
                strings.append(wrap.encode(en, box))
        return markers.repool(s, strings)

    def graphics(self, name, data):
        return gfx.edit(name, data)

    # --- SLPS_017.21 -------------------------------------------------------------------------------------------

    def string(self, row):
        pos, box = row["offset"], row["box"]
        if pos == TITLE_FORMAT:
            return "ＥＧ（０）\u3000%s\u3000%s\u3000%s".encode("cp932")
        if pos == KEEP_JP:
            return japanese(row["jp"])
        if box in FULL_WIDTH:
            return full_width(row["en"].strip(" "))
        return wrap.encode(row["en"], box)

    def executable(self, exe):
        rows = read("EXE")
        refs = exe_text.references(self.original)
        self.log = log = audit.Log(self.original, exe)
        for off, name, *_ in cdimg.entries(self.original):  # cdimg.pack has already moved the members
            if exe[off:off + cdimg.REC] != self.original[off:off + cdimg.REC]:
                log.put(off, exe[off:off + cdimg.REC], f"CD.IMG index {name}")
        text, slots = {}, []
        for r in rows:
            pos, size = r["offset"], r["size"]
            if self.original[pos:pos + size].rstrip(b"\0") != japanese(r["jp"]):
                raise ValueError(f"{r['id']}: script/EXE.json does not match the disc")
            text[pos] = self.expected(r)
            slots.append((pos, pos + size))
        # All strings are laid out again. Only the low blocks (same lui half, 0x8001) take them.
        blocks = []
        for start, end in sorted(s for s in slots if s[1] <= 0x8800):
            if blocks and start <= blocks[-1][1]:
                blocks[-1][1] = max(blocks[-1][1], end)
            else:
                blocks.append([start, end])

        def take(data_size):
            need = (data_size + 3) & ~3
            fits = [b for b in blocks if b[1] - b[0] >= need]
            if not fits:
                raise ValueError(f"no room in the EXE text blocks for {need} bytes")
            block = min(fits, key=lambda b: b[1] - b[0])
            at = block[0]
            block[0] += need
            return at

        sprites, buffer = take(SPRITES), take(BUFFER)
        used = [(sprites, bytes(SPRITES), "password sprites"), (buffer, bytes(BUFFER), "password buffer")]
        placed = {}
        for r in sorted(rows, key=lambda r: -len(text[r["offset"]])):
            data = text[r["offset"]]
            if data not in placed:
                placed[data] = take(len(data) + 1)
                used.append((placed[data], data + b"\0", r["id"]))
            if not refs[r["offset"]]:
                raise ValueError(f"{r['id']}: no reference to move")
        free = bytearray(len(self.original))
        for start, end in slots:
            free[start:end] = b"\1" * (end - start)
        for at, data, by in used:
            free[at:at + len(data)] = bytes(len(data))
            log.put(at, data, by)
        for start, end in audit.spans_of(free):
            log.put(start, bytes(end - start), "cleared string slot")
        for r in rows:
            self.repoint(log, refs[r["offset"]], placed[text[r["offset"]]] + BASE, r["id"])
        self.moved = len(rows)
        for i in range(KEY_CELLS):
            at = KEYBOARD + 2 * i
            if i not in markers.CELLS and self.original[at:at + 2] not in ACTION_KEYS:
                log.put(at, BLANK_KEY, "blank keyboard cell")
        captions = movie.patch(log)
        audit.assemble(log, {"PASSBUF": buffer + BASE, "PASSSPR": sprites + BASE, **captions})
        return bytes(log.exe)

    def expected(self, row):
        """The bytes an EXE string's pointers must lead to."""
        return japanese(row["jp"]) if row["status"] == "data" else self.string(row)

    @staticmethod
    def repoint(log, refs, address, key):
        by = "pointer " + key
        for ref in refs:
            if "+" not in ref:
                log.put(int(ref, 16), struct.pack("<I", address), by)
                continue
            high, low = (int(x, 16) for x in ref.split("+"))
            log.put(high, struct.pack("<H", (address + 0x8000) >> 16), by)
            log.put(low, struct.pack("<H", address & 0xFFFF), by)
