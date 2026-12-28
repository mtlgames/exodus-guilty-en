"""The game's "!SD!" LZSS (decoder at 0x8001D040 in SLPS_017.21).

Header: b"!SD!", u32 decompressed size. Window 0x400 bytes, zero-filled, write position 0x3BE; flag bytes are
read LSB first, 1 = literal, 0 = match (lo, hi): position = lo | (hi & 3) << 8, length = (hi >> 2) + 3.
"""
import struct

MAGIC = b"!SD!"
WINDOW = 0x400
START = 0x3BE


def decompress(data):
    if data[:4] != MAGIC:
        raise ValueError("not !SD! data")
    size = struct.unpack_from("<I", data, 4)[0]
    win = bytearray(WINDOW)
    wpos, pos, flags = START, 8, 0
    out = bytearray()
    while len(out) < size:
        flags >>= 1
        if not flags & 0x100:
            flags = data[pos] | 0xFF00
            pos += 1
        if flags & 1:
            out.append(data[pos])
            win[wpos] = data[pos]
            wpos = (wpos + 1) % WINDOW
            pos += 1
            continue
        lo, hi = data[pos], data[pos + 1]
        pos += 2
        src = lo | (hi & 3) << 8
        for i in range((hi >> 2) + 3):
            byte = win[(src + i) % WINDOW]
            out.append(byte)
            win[wpos] = byte
            wpos = (wpos + 1) % WINDOW
    return bytes(out[:size])
