"""Phase 1 check: the documented formats hold on the whole unpacked disc, and the notes exist.

Needs work/disc/tree (see AGENTS.md). Exit 0 only when every assertion holds.
"""
import struct
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import cdimg
import scjm
import sdlz

ROOT = Path(__file__).resolve().parents[1]
NOTES = ("README.md", "container.md", "script.md", "text-renderer.md", "graphics.md")


def main():
    missing = [n for n in NOTES if not (ROOT / "docs/re" / n).is_file()]
    assert not missing, f"missing notes: {missing}"
    exe = cdimg.EXE.read_bytes()
    entries = cdimg.entries(exe)
    at = 0
    for _, name, sector, size in sorted(entries, key=lambda e: e[2]):
        assert sector == at, f"{name}: hole or overlap at sector {at}"
        at = sector + (size + cdimg.SECTOR - 1) // cdimg.SECTOR
    assert at == cdimg.IMG.stat().st_size // cdimg.SECTOR, "table does not cover CD.IMG"
    scripts = strings = messages = 0
    with cdimg.IMG.open("rb") as img:
        for _, name, sector, size in entries:
            img.seek(sector * cdimg.SECTOR)
            data = img.read(size)
            if data[:4] == sdlz.MAGIC:
                data = sdlz.decompress(data)
                assert len(data) == struct.unpack_from("<I", img_head(img, sector), 4)[0], name
            if not name.endswith(".SBN"):
                continue
            script = scjm.Script(data)
            end = script.code_start
            for _, ins in script.code():
                end = ins[3]
                messages += check_message(ins, len(script.texts()), name)
            assert end == script.code_end, f"{name}: code parse ends at {end:#x}"
            for _, raw in script.texts() + script.names():
                raw.decode("cp932")
            scripts += 1
            strings += len(script.texts())
    print(f"{len(entries)} files, {scripts} scripts, {strings} strings, {messages} message ops: all parse")
    return 0


def img_head(img, sector):
    img.seek(sector * cdimg.SECTOR)
    return img.read(8)


def check_message(ins, count, name):
    """Op 0x3B's first operand is a text record index; returns how many such ops the instruction holds."""
    op, _, operands, _ = ins
    found = 0
    for i, (kind, value, _) in enumerate(operands):
        if kind == 3:
            found += check_message(value, count, name)
        elif op == 0x3B and i == 0:
            assert value < count, f"{name}: message {value} of {count}"
            found += 1
    return found


if __name__ == "__main__":
    sys.exit(main())
