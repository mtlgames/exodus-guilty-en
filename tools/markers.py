"""Phase 5 stress disc. No edits to the source dump or translation files."""
import json
import math
import struct

import cdimg
from scjm import Script

ROOT = cdimg.ROOT
OUT = ROOT / "work/markers"
TORTURE = "".join(map(chr, range(32, 127))) + "  MW"
FOX = " The quick brown fox jumps over the lazy dog. 0123456789"
ANSWERS = {"ようがん": "LAVA", "まぐま": "MAGMA", "さかな": "FISH", "ぎょるい": "FISHES",
           "おさかな": "FISH", "ぎょかいるい": "FISH", "やま": "MOUNT", "さんみゃく": "RANGE",
           "くうき": "AIR", "さんそ": "OXYGEN"}
# The board and entered letters are sprites. Keep the existing two-byte
# tile indices internally. The phase 6 artwork follows this same cell order.
CELLS = (0, 1, 2, 3, 4, 6, 7, 8, 9, 10, 12, 13, 14, 15, 16, 17, 18,
         19, 20, 21, 23, 24, 25, 26, 27, 29)


def password(word, exe):
    if not 1 <= len(word) <= 6 or not word.isascii() or not word.isalpha() or not word.isupper():
        raise ValueError(word)
    keys = memoryview(exe)[0x68400:0x684cc]
    indices = [CELLS[ord(c) - 65] for c in word]
    return b"".join(keys[2*i:2*i+2] for i in indices)


def read(name):
    return json.loads((ROOT / "script" / (name + ".json")).read_text("utf8"))


def fill(label, width):
    if len(label) > width:
        raise ValueError((label, width))
    if len(label) == width:
        return label
    return (label + FOX * 2)[:width - 1] + "X"


def scenario(row, box):
    tag = "[" + row["id"] + "]"
    if box == "dialogue":
        line = fill(tag, 50)
        if row["id"] == "A020_0056":
            return line + TORTURE + "X" + r"\c" + tag + r" Odd!\c"
        if row["id"] in ("A010_0057", "A020_0057"):
            return tag + r" \b1\i20\b0! Ready?\c"
        return line + r"\c"
    if box == "book":
        # The 280-sprite pool is shared with the rest of the scene.
        middle = [fill(tag, width) for width in [17, 18] * 4]
        return fill(tag, 50) + r"\n".join(middle + [fill(tag, 50)]) + r"\c"
    if box == "choice" and row["id"].startswith("B050_"):
        i = int(row["id"][-4:])
        if 105 <= i <= 120:
            return fill(tag, 24)
        if 149 <= i <= 151:
            return fill(tag, 18)
        if 152 <= i <= 167:
            return fill(tag, 22)
    return fill(tag, {"choice": 34, "location": 22}[box])


def literal(row):
    pos, box, size = row["offset"], row["box"], row["size"]
    tag = f"[{pos & 65535:04X}]" if pos < 0x80000 else f"[H{pos & 4095:03X}]"
    if pos == 0x2244:
        # 0x8003a4fc overwrites bytes 6 and 7 with a full-width slot number.
        return tag + "00 %s%s %s %s "
    if pos == 0x2208:
        return fill(tag, 50)
    if "{lf}" in row["jp"]:
        widths = {0x30bc: (12, 11, 11, 10, 10), 0x3138: (10, 7), 0x314c: (16, 16),
                  0x3198: (16, 13), 0x2844: (22, 22)}[pos]
        return "".join(fill(tag + str(i), width) + "\n" for i, width in enumerate(widths))
    limit = {"location": 22, "item": 20, "description": 48, "era_status": 24,
             "save_era": 6, "save_name": 8}.get(box, 50)
    if pos in (0xC14, 0x31D4):
        limit = 14
    n = min(limit, size - 1)
    if box in ("location", "save_name", "save_era", "era_status"):
        n -= n % 2
    return fill(tag, n)


def encode(text):
    # Backslash starts an escape. DEL is an otherwise unused 8x16 cell.
    return text.replace(TORTURE, TORTURE.replace("\\", "\x7f")).encode("ascii")


def drawn(key, box, text):
    """Export physical lines. A full line has already advanced the cursor."""
    if box in ("dialogue", "book"):
        if TORTURE in text:
            return r"\n".join([text[:50], text[50:100], text[100:150], text[152:-2]])
        if box == "book":
            return text[:50] + r"\n" + text[50:-2]
        return text.removesuffix(r"\c").replace(r"\c", r"\n").replace(r"\b1\i20\b0", "M" * 20)
    if key == "EXE_02244":
        return text % ("E" * 6, "N" * 8, "L" * 22, "T" * 10)
    return text.rstrip("\n").replace("\n", r"\n")


def group(key, box):
    if key.startswith("B050_") and box == "choice":
        i = int(key[-4:])
        if 105 <= i <= 120:
            return "gear"
        if 149 <= i <= 151:
            return "parent"
        if 152 <= i <= 167:
            return "submenu"
    return {"EXE_02844": "slot", "EXE_03138": "confirm", "EXE_0314C": "retry"}.get(key, box)


def repool(s, strings):
    pool = bytearray()
    for text in strings:
        if b"\0" in text:
            raise ValueError("embedded NUL")
        pool.extend(struct.pack("<H", len(text) + 1) + text + b"\0")
    new = bytearray(s.data[:s.text_start]) + pool + b"\0\0" + s.data[s.names_start:]
    delta = len(new) - s.size
    struct.pack_into("<I", new, 4, len(new))
    struct.pack_into("<II", new, 20, s.names_start + delta, s.tail_start + delta)
    check = Script(new)
    if [x for _, x in check.texts()] != strings or check.names() != s.names():
        raise ValueError("SCJM rebuild mismatch")
    return bytes(new)


class Markers:
    def __init__(self):
        self.sizes = {}
        self.lines = []
        self.places = {r["jp"]: literal(r) for r in read("EXE")
                       if r["box"] in ("location", "era_status")}
        self.original = None
        self.owners = {r["id"]: r for f in (ROOT / "script").glob("*.json")
                       if f.stem not in ("EXE", "data") for r in read(f.stem) if "jp" in r}

    def record(self, row, src, marker):
        key, box = row["id"], src["box"]
        self.lines.append((key, group(key, box), src["jp"], drawn(key, box, marker)))

    def script(self, name, raw):
        s = Script(raw)
        strings = []
        for row, (off, jp) in zip(read(name), s.texts(), strict=True):
            src = self.owners[row.get("ref", row["id"])]
            if row["offset"] != off + s.text_start or src["jp"].encode("cp932") != jp:
                raise ValueError(row["id"])
            if src["box"] == "answer":
                strings.append(password(ANSWERS[src["jp"]], self.original))
                continue
            marker = scenario(row, src["box"])
            if src["box"] == "location":
                marker = self.places.get(src["jp"], marker)
            if name == "B050" and src["box"] == "dialogue":
                marker *= max(1, math.ceil(2.1 * len(jp) / len(marker)))
            self.record(row, src, marker)
            strings.append(encode(marker))
        result = repool(s, strings)
        if name == "B050" and Script(result).names_start - s.text_start < 2 * (s.names_start - s.text_start):
            raise ValueError("B050 text did not reach twice the original pool size")
        self.sizes[name.lower()] = len(result)
        return result

    def executable(self, exe):
        for row in read("EXE"):
            if row["status"] == "data":
                continue
            pos, size = row["offset"], row["size"]
            marker = literal(row)
            if row["box"] in ("location", "era_status"):
                marker = self.places[row["jp"]]
            data = encode(marker) + b"\0"
            if len(data) > size or exe[pos:pos + size].rstrip(b"\0") != row["jp"].replace("{lf}", "\n").encode("cp932"):
                raise ValueError(row["id"])
            exe[pos:pos + size] = data.ljust(size, b"\0")
            self.record(row, row, marker)
        font = 0x63ab8
        for code, bits in [(126, "00000000000062918c00000000000000"),
                           (127, "80404020201010080804040202010100")]:
            start = font + (code - 32) * 16
            exe[start:start+16] = bytes.fromhex(bits)

    def export(self):
        if len(self.lines) != 23573 - 1230 + 193 or len(self.sizes) != 273:
            raise ValueError((len(self.lines), len(self.sizes)))
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "sizes.json").write_text(json.dumps(self.sizes, indent=2), "ascii")
        with (OUT / "text.tsv").open("w", encoding="utf8") as f:
            print("#id\tgroup\tjp\ten", file=f)
            for key, box, jp, en in self.lines:
                jp = jp.replace("{lf}", r"\n")
                print(key, box, jp, en, sep="\t", file=f)
                if box in ("dialogue", "book"):
                    print(key + "#log", "log", jp, en, sep="\t", file=f)
        print(f"{len(self.lines)} markers, largest SCJM {max(self.sizes.values())} bytes")
