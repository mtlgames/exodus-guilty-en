"""The EXE write audit (references/pipeline.md, "Checks").

Every write to SLPS_017.21 goes through Log.put, which refuses a second writer on the same byte. The build saves the log
to build/writes.txt and tools/insert_check.py hands it to tools/romdiff.py --writes. The assembler's writes are read
off its output (assembled onto the EXE, onto all 00 and onto all FF), each code hook must replace the instructions
named in HOOKS, and no branch or address in the original may land inside overwritten code.
"""
import hashlib
import struct
import subprocess
import tempfile
from pathlib import Path

import cdimg
import exe_text
import movie

ROOT = cdimg.ROOT
BASE = exe_text.BASE
WRITES = ROOT / "build/writes.txt"

# RAM address: the original instructions tools/asm/*.asm replaces there (little-endian bytes).
HOOKS = {
    0x80022EB0: "0000e48c0400e5840000c4ac0400c5a40600e480000000000600c4a0",  # location copy
    0x80021E44: "ffffa524801805002118650040180300",  # choice list: width from 10 pixels a cell
    0x80021E58: "10006324",
    0x8002A7A8: "2ca8000c",                  # jal the full-width number printer
    0x8002B3C4: "32004228",                  # message log: 50 characters a row
    0x8002B870: "dbac000c82000524",          # message log: full-width digits
    0x8002B87C: "0aad000c4f000524",
    0x8002B8A0: "dbac000c82000524",
    0x8002B8B0: "4f00a5240aad000c",
    0x8002FED4: "eb22010c",                  # place label: strlen, 10 pixels a letter
    0x8002FEF4: "801810002118700040180300",
    0x80041220: "eb22010c",                  # item name, then description: the same
    0x80041228: "8018020021186200",
    0x80041234: "40180300",
    0x80041264: "eb22010c",
    0x8004126C: "8018020021186200",
    0x80041278: "40180300",
    0x80077B50: "5000",                      # item window: x, width
    0x80077B54: "e001",
    0x80043768: "eb22010c",                  # lists with stored rows: the same
    0x80043794: "0a000224",
    0x8002B938: "0900e228",                  # message log rows: 8 and page steps
    0x8002B94C: "f8fff124",
    0x8002B950: "08001224",
    0x8002BA14: "08003126",
    0x8002BA4C: "f8ff3126",
    0x80039744: "192f010c",                 # jal LoadImage (movie strips)
    0x800399D0: "1723010c",                  # jal sprintf (movie file name)
    0x8003A4EC: "1000a2af",                  # memory card title argument
    0x80042984: "dc0012241f80023c48415124",  # password screen from here to 0x80043310
    0x800429CC: "22000224",
    0x800429F0: "200052260600622a",
    0x80042A30: "1f80023c",
    0x80042A38: "48415024",
    0x80042A60: "0600222a",
    0x80042A98: "1f80023c",
    0x80042AA0: "48415024",
    0x80042AC4: "0600222a",
    0x80042B10: "1f80023c48415224",
    0x80042E24: "00210400dc0084243c0e838f2c0002241000bfaf080064a4",
    0x80042EC4: "0b000324",
    0x80042ECC: "1f80023c384142240b004224",
    0x80042EEC: "1f80143c",
    0x80042EF4: "38419126",
    0x80042F98: "0a008228",
    0x80042FA0: "1f80023c3a414524",
    0x80042FBC: "0a008228",
    0x80042FCC: "0a0020a2",
    0x80042FD4: "0b0020a2",
    0x8004306C: "0c004228",
    0x800430B0: "0c006228",
    0x80043310: "38418426",
}

# Whole functions tools/asm/font.asm replaces in place: {address: (bytes, SHA-1 of the original)}. Callers enter at the
# start only, which incoming() proves.
FUNCTIONS = {
    0x800218FC: (612, "62d77da2ac004c3ba46a012986bc793e1d49efcf"),  # the choice list's cell counter
    0x80029400: (356, "3376c0f77561f709c1ed206fe4f688aec577b208"),  # half-width letter to video memory
    0x80029634: (80, "1812af2ba16c4bd38f1378bc6e6fc2c71e66530d"),   # its sprite
    0x80029928: (296, "a4ab57bcaf09c60ceb0f744a437693dd89375bde"),  # its printer
    0x80029AFC: (120, "58cdbb361f7f04eb9fc06be7f04d69f706f0ed6f"),  # half a step to the right
}


def hook_ranges():
    """[(start, end)] in the file: every place outside the dead code that the assembler writes."""
    sizes = {a: len(bytes.fromhex(x)) for a, x in HOOKS.items()} | {a: n for a, (n, _) in FUNCTIONS.items()}
    return [(a - BASE, a - BASE + n) for a, n in sorted(sizes.items())]


class Log:
    def __init__(self, original, exe):
        self.original, self.exe = bytes(original), bytearray(exe)
        self.writes = {}  # offset: (new bytes, writer)
        self.owner = bytearray(len(original))

    def put(self, at, data, by):
        data = bytes(data)
        if self.writes.get(at, (None,))[0] == data:  # one LUI feeding several pointers
            return
        if at < 0 or at + len(data) > len(self.exe) or any(self.owner[at:at + len(data)]):
            raise ValueError(f"{by}: write at {at:#x} overlaps another writer or leaves the EXE")
        self.owner[at:at + len(data)] = b"\1" * len(data)
        self.writes[at] = data, by
        self.exe[at:at + len(data)] = data

    def lines(self):
        return [f"{at:X} {self.original[at:at + len(data)].hex()} {data.hex()} {by}\n"
                for at, (data, by) in sorted(self.writes.items()) if data]

    def save(self, path=WRITES):
        path.parent.mkdir(exist_ok=True)
        path.write_text("".join(self.lines()), encoding="utf-8")


def spans_of(mask):
    """[(start, end)] of the true runs."""
    out, start = [], None
    for i, value in enumerate([*mask, 0]):
        if value and start is None:
            start = i
        elif not value and start is not None:
            out.append((start, i))
            start = None
    return out


def _armips(exe, equ):
    tool = next((ROOT / "tools/armips").rglob("armips.exe"))
    with tempfile.TemporaryDirectory(dir=ROOT / "work", prefix="asm-") as folder:
        src, out = Path(folder) / "in.bin", Path(folder) / "out.bin"
        src.write_bytes(exe)
        args = [str(tool), str(ROOT / "tools/asm/patches.asm"), "-strequ", "EXE_IN", str(src),
                "-strequ", "EXE_OUT", str(out)]
        for name, value in equ.items():
            args += ["-equ", name, hex(value)]
        args += ["-root", str(ROOT / "tools/asm")]
        result = subprocess.run(args, capture_output=True, text=True, cwd=folder)
        if result.returncode:
            raise ValueError(f"armips failed: {result.stdout}{result.stderr}")
        return out.read_bytes()


def asm_spans(size, equ):
    """The file ranges the assembler writes, whatever was there before."""
    written = bytearray(size)
    for fill in (b"\x00", b"\xff"):
        for i, (a, b) in enumerate(zip(fill * size, _armips(fill * size, equ), strict=True)):
            if a != b:
                written[i] = 1
    return spans_of(written)


def check_hooks(original, spans):
    """Every assembled span outside the caption code is a HOOKS or FUNCTIONS entry whose original is the expected one."""
    code = movie.CODE[0] - BASE, movie.CODE[0] - BASE + movie.CODE[1]
    for address, expected in HOOKS.items():
        at, want = address - BASE, bytes.fromhex(expected)
        if original[at:at + len(want)] != want:
            raise ValueError(f"hook {address:#x}: the original has {original[at:at + len(want)].hex()}, not {expected}")
    for address, (size, expected) in FUNCTIONS.items():
        if hashlib.sha1(original[address - BASE:address - BASE + size]).hexdigest() != expected:
            raise ValueError(f"function {address:#x}: not the original's")
    outside = [s for s in spans if not code[0] <= s[0] < s[1] <= code[1]]
    expected = spans_of_ranges(len(original), hook_ranges())
    if outside != expected:
        text = [[(hex(a + BASE), b - a) for a, b in x] for x in (outside, expected)]
        raise ValueError(f"the assembler writes {text[0]}, not the places named in audit.HOOKS and FUNCTIONS {text[1]}")


def targets(exe):
    """(source offset, target offset) of every branch, jump, pointer word and address pair, read from every word."""
    for pos in range(0x800, len(exe) - 3, 4):
        word, = struct.unpack_from("<I", exe, pos)
        op = word >> 26
        if op in (2, 3):
            yield pos, (((pos + BASE) & 0xF0000000) | ((word & 0x3FFFFFF) << 2)) - BASE
        elif op in (4, 5, 6, 7) or (op == 1 and word >> 16 & 31 in (0, 1, 16, 17)):
            offset = word & 0xFFFF
            yield pos, pos + 4 + 4 * (offset - ((offset & 0x8000) << 1))
    for target, refs in exe_text.references(exe).items():
        for ref in refs:
            yield int(ref.split("+")[0], 16), target


def incoming(original, hooks, dead):
    """Problems: something in the original that lands inside a hook (past its first instruction), or anywhere in
    a function the caption code took over (from outside those functions)."""
    inside = bytearray(len(original))
    for start, end in hooks:
        inside[start + 1:end] = b"\1" * (end - start - 1)
    taken = bytearray(len(original))
    for start, end in dead:
        taken[start:end] = b"\1" * (end - start)
    found = []
    for source, target in targets(original):
        if not 0 <= target < len(original):
            continue
        hook = inside[target] and not any(a <= source < b and a <= target < b for a, b in hooks)
        if hook or (taken[target] and not taken[source]):
            found.append(f"{source + BASE:#x} points into overwritten code at {target + BASE:#x}")
    return found


def dead_ranges():
    return [(a - BASE, a - BASE + n) for a, n in (movie.CODE, *movie.DEAD)]


def assemble(log, equ):
    """Apply tools/asm/patches.asm to log.exe, one logged write per assembled range."""
    size = len(log.exe)
    spans = asm_spans(size, equ)
    check_hooks(log.original, spans)
    if bad := incoming(log.original, spans_of_ranges(size, hook_ranges()), dead_ranges()):
        raise ValueError("\n".join(bad))
    built = _armips(bytes(log.exe), equ)
    for start, end in spans:
        log.put(start, built[start:end], f"asm {start + BASE:#x}")
    if built != bytes(log.exe):
        raise ValueError("the assembler wrote outside its measured ranges")


def spans_of_ranges(size, ranges):
    """Adjacent and overlapping ranges merged."""
    mask = bytearray(size)
    for start, end in ranges:
        mask[start:end] = b"\1" * (end - start)
    return spans_of(mask)
