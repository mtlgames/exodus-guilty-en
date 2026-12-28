"""CD.IMG index: a table in SLPS_017.21 of (name[16], u32 start sector, u32 size) records.

Usage: python -X utf8 tools/cdimg.py list | extract OUTDIR   (run from the repo root)
"""
import collections
import pathlib
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
EXE = ROOT / "work/disc/tree/SLPS_017.21"
IMG = ROOT / "work/disc/tree/CD.IMG"
TABLE = 0x56894  # file offset of the first record (A000A.BGG)
REC = 24
SECTOR = 2048


def _record(exe, off):
    name, sector, size = struct.unpack_from("<16sII", exe, off)
    name, _, rest = name.partition(b"\0")
    if not name or rest.strip(b"\0") or b"." not in name or not all(33 <= c < 127 for c in name):
        return None
    return name.decode("ascii"), sector, size


def entries(exe=None):
    exe = exe if exe is not None else EXE.read_bytes()
    out, off = [], TABLE
    while rec := _record(exe, off):
        out.append((off, *rec))
        off += REC
    return out


def pack(exe, img, files):
    """Write ordered (name, bytes) pairs to an empty stream and rebuild the EXE index in place."""
    for (off, original, _, _), (name, data) in zip(entries(exe), files, strict=True):
        if name != original:
            raise ValueError(f"expected {original} at index offset {off:#x}, got {name}")
        sector = img.tell() // SECTOR
        struct.pack_into("<16sII", exe, off, name.encode("ascii"), sector, len(data))
        img.write(data)
        img.write(b"\x55" * (-len(data) % SECTOR))


def main(argv):
    ents = entries()
    if argv[:1] == ["extract"]:
        dst = pathlib.Path(argv[1])
        dst.mkdir(parents=True, exist_ok=True)
        with IMG.open("rb") as img:
            for _, name, sector, size in ents:
                img.seek(sector * SECTOR)
                (dst / name).write_bytes(img.read(size))
        print(len(ents), "files ->", dst)
        return 0
    ext, total = collections.Counter(), collections.Counter()
    for _, name, _, size in ents:
        e = name.rsplit(".", 1)[-1]
        ext[e] += 1
        total[e] += size
    order = sorted((s, z) for _, _, s, z in ents)
    gaps = sum(1 for (s, z), (s2, _) in zip(order, order[1:]) if s + (z + SECTOR - 1) // SECTOR != s2)
    end = max(s + (z + SECTOR - 1) // SECTOR for s, z in order)
    print(len(ents), "entries; table ends", hex(TABLE + len(ents) * REC), "; data ends at sector", end,
          "of", IMG.stat().st_size // SECTOR, "; non-contiguous joins", gaps)
    for e, n in ext.most_common():
        print(e, n, total[e])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
