"""Original SLPS_017.21 text blocks and references, in EXE file offsets."""
import struct
from collections import defaultdict

BASE = 0x80010000 - 0x800
# Start, exclusive end (including NUL padding), use.
BLOCKS = (
    (0x81C, 0x9DC, "option"),
    (0xC14, 0xC40, "era_status"),
    (0x13E4, 0x1858, "item"),
    (0x21E4, 0x2208, "save_name"),
    (0x2208, 0x2260, "save_format"),
    (0x2260, 0x28F8, "card"),
    (0x29C8, 0x29D4, "location"),
    (0x29D4, 0x29E8, "map"),
    (0x29E8, 0x3088, "description"),
    (0x3094, 0x30BC, "inventory"),
    (0x30BC, 0x30F8, "system_menu"),
    (0x3138, 0x3170, "password_menu"),
    (0x3198, 0x31B8, "era_menu"),
    (0x31B8, 0x31E4, "era_status"),
    (0x31E4, 0x34C4, "location"),
    (0x81F3C, 0x81F44, "location"),
    (0x82074, 0x82094, "item"),
    (0x82A60, 0x82A78, "save_era"),
    (0x82C20, 0x82C58, "location"),
)


def references(exe):
    """Direct pointers and LUI + ADDIU pairs. Keep both halves for relocation."""
    refs = defaultdict(list)
    for pos in range(0x800, len(exe), 4):
        word, = struct.unpack_from("<I", exe, pos)
        if BASE <= word < BASE + len(exe):
            refs[word - BASE].append(f"{pos:05X}")
        if word >> 26 != 15 or not 0x8001 <= word & 0xFFFF <= 0x8009:
            continue
        reg = word >> 16 & 31
        # A single LUI can feed several loads (three copies of "Prologue").
        for low in range(pos + 4, min(pos + 100, len(exe)), 4):
            ins, = struct.unpack_from("<I", exe, low)
            op = ins >> 26
            if op == 9 and ins >> 21 & 31 == reg:
                imm, = struct.unpack_from("<h", exe, low)
                addr = ((word & 0xFFFF) << 16) + imm
                refs[addr - BASE].append(f"{pos:05X}+{low:05X}")
            if ins >> 16 & 31 == reg and op in (8, 9, 13, 15, 32, 33, 35, 36, 37):
                break
    return refs


def items(exe):
    """Recover the pairs from the pointer table, including four out-of-line names."""
    result = {}
    for i in range(40):
        jp, english = struct.unpack_from("<II", exe, 0x63570 - 8 * i)
        result[jp - BASE] = ("item", english - BASE)
        result[english - BASE] = ("official", jp - BASE)
    if len(result) != 80:
        raise ValueError("incomplete item name table")
    return result


def records(exe):
    refs = references(exe)
    pairs = items(exe)
    for start, end, box in BLOCKS:
        pos = start
        while pos < end:
            stop = exe.index(0, pos, end)
            following = (stop + 4) & ~3
            if stop == pos or following > end or any(exe[stop:following]) or not refs[pos]:
                raise ValueError(f"invalid or unreferenced EXE record at {pos:#x}")
            for inside in range(pos + 1, following):
                if inside in refs:
                    raise ValueError(f"interior EXE target at {inside:#x}: {refs[inside]}")
            kind, partner = pairs.pop(pos) if box == "item" else (box, None)
            yield pos, following, kind, refs[pos], partner
            pos = following
    if pairs:
        raise ValueError(f"uncovered item pointers: {pairs}")
