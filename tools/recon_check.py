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
            for uses in script.text_refs():
                if uses[0][0] == 0x3B:
                    messages += len(uses)
            for _, raw in script.texts() + script.names():
                raw.decode("cp932")
            scripts += 1
            strings += len(script.texts())
    print(f"{len(entries)} files, {scripts} scripts, {strings} strings, {messages} message ops: all parse")
    return 0


def img_head(img, sector):
    img.seek(sector * cdimg.SECTOR)
    return img.read(8)


if __name__ == "__main__":
    sys.exit(main())
