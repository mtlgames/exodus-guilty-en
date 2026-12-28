"""Save editor: change a game-written memory card's save and fix its checksum.

Usage: python -X utf8 tools/debug/save.py IN.mcd OUT.mcd [--script NAME] [--poke OFFSET=HEXBYTES ...]

The game's save is the card block of file "BISLPS-01721FILEn" (8 KB). Its u32 at 0x204 is the XOR of every other
word of the block, and the u32 at 0x200 is that value's complement. The current script's name is at 0xFF0
("a020.SBN"), so --script makes the save load into another script.
"""
import argparse
import struct
import sys

BLOCK, SUM_AT, SCRIPT_AT = 0x2000, 0x200, 0xFF0


def save_block(card):
    """File offset of the first block holding the game's save."""
    for slot in range(1, 16):
        frame = card[slot * 128:(slot + 1) * 128]
        if frame[0] == 0x51 and frame[10:].startswith(b"BISLPS-01721"):
            return slot * BLOCK
    raise SystemExit("no Exodus Guilty save on this card")


def checksum(block):
    words = struct.unpack("<%dI" % (BLOCK // 4), block)
    total = 0
    for i, word in enumerate(words):
        if i not in (SUM_AT // 4, SUM_AT // 4 + 1):
            total ^= word
    return total


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--script", help="script name without .SBN, e.g. c600")
    ap.add_argument("--poke", action="append", default=[], help="block offset=bytes, both hex")
    a = ap.parse_args(argv)
    with open(a.src, "rb") as f:
        card = bytearray(f.read())
    base = save_block(card)
    block = card[base:base + BLOCK]
    if struct.unpack_from("<I", block, SUM_AT + 4)[0] != checksum(bytes(block)):
        raise SystemExit("checksum of the source save doesn't match: unknown layout")
    if a.script:
        name = a.script.lower().encode("ascii") + b".SBN"
        if len(name) > 12:
            raise SystemExit("script name too long")
        block[SCRIPT_AT:SCRIPT_AT + 12] = name.ljust(12, b"\0")
    for poke in a.poke:
        off, data = poke.split("=")
        off, data = int(off, 16), bytes.fromhex(data)
        block[off:off + len(data)] = data
    total = checksum(bytes(block))
    struct.pack_into("<II", block, SUM_AT, total ^ 0xFFFFFFFF, total)
    card[base:base + BLOCK] = block
    with open(a.out, "wb") as f:
        f.write(card)
    return 0


if __name__ == "__main__":
    sys.exit(main())
