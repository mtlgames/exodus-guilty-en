"""Dump original text to script/ or verify the existing sources against a fresh disc unpack."""
import argparse
import json
import struct
import tempfile
from collections import Counter
from functools import lru_cache
from pathlib import Path

import build
import cdimg
import check_rom
import exe_text
import scjm
import sdlz
from tbl import Table

SCRIPT = build.ROOT / "script"


def japanese_table():
    """Build the Thingy table from Windows-31J. Keep ASCII backslash commands literal."""
    lines = ["0A={lf}", r"20=\s"]
    lines.extend(f"{i:02X}={chr(i)}" for i in range(33, 127))
    for lead in (*range(0x81, 0xA0), *range(0xE0, 0xFD)):
        for trail in range(0x40, 0xFD):
            raw = bytes((lead, trail))
            try:
                char = raw.decode("cp932")
            except UnicodeDecodeError:
                continue
            if char.encode("cp932") == raw:
                lines.append(f"{raw.hex()}={char}")
    return Table(lines)


class Extractor:
    def __init__(self, lang):
        self.lang = lang
        self.table = japanese_table()
        self.files = {}
        self.first = {}
        self.counts = Counter()
        self.data = []

    @lru_cache(maxsize=8192)
    def convert(self, raw):
        jp, used = self.table.decode(raw, length=len(raw))
        if used != len(raw) or jp != raw.decode("cp932").replace("\n", "{lf}"):
            raise ValueError(f"unmapped bytes in {jp!r}")
        return jp, self.table.encode(jp)

    def row(self, ident, box, jp, **fields):
        return {"id": ident, "box": box, **fields, "jp": jp, self.lang: "", "max": None,
                "status": "new", "notes": ""}

    def scenario(self, scene, raw):
        s = scjm.Script(raw)
        refs = s.text_refs()
        rows = []
        symbols = bytearray()
        for pos, target, label in s.labels():
            jp, encoded = self.convert(label)
            self.data.append({"id": f"{scene}_L{pos:04X}", "box": "symbol", "status": "data",
                              "target": target, "jp": jp})
            symbols += struct.pack("<HH", (target - s.code_start) // 2, len(encoded) + 1) + encoded + b"\0"
        if symbols + bytes(4) != raw[s.code_end:s.text_start]:
            raise ValueError(f"{scene}: label table differs")

        pool = bytearray()
        for index, ((relative, text), uses) in enumerate(zip(s.texts(), refs, strict=True)):
            ident = f"{scene}_{index:04d}"
            box = scjm.TEXT_OPS[uses[0][0]]
            jp, encoded = self.convert(text)
            if relative != len(pool) or encoded != text:
                raise ValueError(f"{ident}: text round trip failed")
            pool += struct.pack("<H", len(encoded) + 1) + encoded + b"\0"
            fields = {"offset": s.text_start + relative, "ptr": [p for _, p in uses]}
            # The first slot owns the translation. A later slot can override it by ID.
            first = self.first.setdefault((box, text), ident)
            if first == ident:
                row = self.row(ident, box, jp, **fields)
                if box == "answer":
                    row["notes"] = "Password comparison key. Coordinate with the Latin keyboard and riddle."
            else:
                row = {"id": ident, "ref": first, **fields}
            rows.append(row)
            self.counts[box] += 1
            self.counts["refs"] += len(uses)
        if pool + bytes(2) != raw[s.text_start:s.names_start]:
            raise ValueError(f"{scene}: uncovered text pool bytes")
        if any(not name.isascii() for _, name in s.names()):
            raise ValueError(f"{scene}: non-ASCII resource name")
        if raw[s.tail_start:] not in (bytes(2), b"\1\0\0\0\0"):
            raise ValueError(f"{scene}: unknown tail data")
        if scene in self.files:
            raise ValueError(f"duplicate scene {scene}")
        self.files[scene] = rows
        self.counts["scripts"] += 1
        self.counts["pool_bytes"] += len(pool) + 2

    def executable(self, exe):
        rows = []
        for pos, end, box, refs, partner in exe_text.records(exe):
            raw = exe[pos:end]
            jp, encoded = self.convert(raw.rstrip(b"\0"))
            if encoded + bytes(4 - len(encoded) % 4) != raw:
                raise ValueError(f"EXE {pos:#x}: string or padding differs")
            row = self.row(f"EXE_{pos:05X}", box, jp, offset=pos, ptr=refs, size=len(raw))
            if partner is not None:
                row["pair"] = f"EXE_{partner:05X}"
            if box == "official":
                row["status"] = "data"
                row["notes"] = "Original English item name."
            if pos == 0x29C8:
                row["notes"] = "Three fixed 11-byte copies including NUL. Check code before expanding."
            rows.append(row)
            self.counts["exe_refs"] += len(refs)
            self.counts["exe_bytes"] += len(raw)
        self.files["EXE"] = rows
        self.counts["exe"] = len(rows)

        # Fixed data, not C strings. The punctuation map stores each code little-endian.
        for start, end, kind in ((0x68400, 0x684CC, "keyboard"), (0x7AA80, 0x7AAC2, "punctuation")):
            data = exe[start:end]
            if kind == "punctuation":
                data = b"".join(data[i:i+2][::-1] for i in range(0, len(data), 2))
            jp, encoded = self.convert(data)
            if encoded != data:
                raise ValueError(f"EXE {kind} differs")
            self.data.append({"id": f"EXE_{start:05X}", "box": kind, "status": "data",
                              "offset": start, "size": len(data), "jp": jp})

    def read(self, tree):
        exe = (tree / cdimg.EXE.name).read_bytes()
        self.executable(exe)
        with (tree / cdimg.IMG.name).open("rb") as img:
            for _, filename, sector, size in cdimg.entries(exe):
                if filename.endswith(".SBN"):
                    img.seek(sector * cdimg.SECTOR)
                    self.scenario(filename[:-4], sdlz.decompress(img.read(size)))
        self.files["data"] = self.data
        self.counts.update(unique=len(self.first), data=len(self.data))
        expected = dict(scripts=273, dialogue=20286, choice=139, location=258, book=1660,
                        answer=1230, refs=30036, unique=3339, pool_bytes=4988745,
                        exe=233, exe_refs=241, exe_bytes=6260, data=72)
        for key, count in expected.items():
            if self.counts[key] != count:
                raise ValueError(f"{key}: expected {count}, got {self.counts[key]}")


def dump(files, folder):
    folder.mkdir(parents=True, exist_ok=True)
    if any(folder.glob("*.json")):
        raise FileExistsError(f"refusing to overwrite {folder}. Use --check or --out DIR")
    for name, rows in files.items():
        with (folder / f"{name}.json").open("x", encoding="utf-8", newline="\n") as out:
            json.dump(rows, out, indent=1, ensure_ascii=False)
            out.write("\n")


def verify(files, folder, lang):
    actual = {path.stem for path in folder.glob("*.json")}
    if actual != files.keys():
        raise ValueError(f"script file mismatch: {sorted(actual ^ files.keys())}")
    for name, source in files.items():
        rows = json.loads((folder / f"{name}.json").read_text(encoding="utf-8-sig"))
        if len(rows) != len(source):
            raise ValueError(f"{name}: expected {len(source)} rows, got {len(rows)}")
        for row, original in zip(rows, source):
            for key, value in original.items():
                if key in (lang, "notes", "max") or (key == "status" and value != "data"):
                    continue
                if row.get(key) != value:
                    raise ValueError(f"{original['id']}: {key} differs from the original")
            if "ref" in original and "jp" in row:
                raise ValueError(f"{original['id']}: unexpected second source")
            if lang in original and not isinstance(row.get(lang), str):
                raise ValueError(f"{original['id']}: missing {lang} field")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify sources without writing them")
    parser.add_argument("--out", type=Path, default=SCRIPT, help="script folder")
    parser.add_argument("--lang", default="en", help="target language field")
    args = parser.parse_args()
    if args.lang in {"id", "jp", "ref", "box", "ptr", "size", "offset", "pair", "max", "status", "notes"}:
        parser.error("target language conflicts with a source field")
    check_rom.check()
    work = build.ROOT / "work"
    work.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=work, prefix="extract-") as folder:
        stage = Path(folder)
        build.run_tool(stage, "dumpsxiso", "-x", "tree", "-s", "layout.xml", build.SOURCE.with_suffix(".cue"))
        source = Extractor(args.lang)
        source.read(stage / "tree")
    if not args.check:
        dump(source.files, args.out)
    verify(source.files, args.out, args.lang)
    print("Original disc round trip and source coverage OK:", dict(source.counts))


if __name__ == "__main__":
    main()
