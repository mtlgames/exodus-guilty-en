"""The game's "!SD!" LZSS (decoder at 0x8001D040 in SLPS_017.21).

Header: b"!SD!", u32 decompressed size. Window 0x400 bytes, zero-filled, write position 0x3BE; flag bytes are
read LSB first, 1 = literal, 0 = match (lo, hi): position = lo | (hi & 3) << 8, length = (hi >> 2) + 3.
"""
import struct

MAGIC = b"!SD!"
WINDOW = 0x400
START = 0x3BE
LOOKAHEAD = WINDOW - START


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


def compress(data):
    """Reproduce the game's LZSS search order, including ties between equal-length matches."""
    out = bytearray(MAGIC + struct.pack("<I", len(data)))
    if not data:
        return bytes(out)

    # One search tree per first byte. Nodes are window positions, keyed by the
    # next 66 bytes. The first longest match on the insertion path wins.
    nil = WINDOW
    left = [nil] * (WINDOW + 1)
    right = [nil] * (WINDOW + 257)  # extra slots are tree roots
    parent = [nil] * (WINDOW + 1)
    keys = [b""] * WINDOW

    def transplant(old, new):
        p = parent[old]
        if right[p] == old:
            right[p] = new
        else:
            left[p] = new
        parent[new] = p
        parent[old] = nil

    def remove(node):
        if parent[node] == nil:
            return
        a, b = left[node], right[node]
        if a == nil or b == nil:
            transplant(node, b if a == nil else a)
            return
        # Promote the predecessor, preserving the shape of the original encoder's tree.
        pred = a
        while right[pred] != nil:
            pred = right[pred]
        if pred != a:
            transplant(pred, left[pred])
            left[pred] = a
            parent[a] = pred
        right[pred] = b
        parent[b] = pred
        transplant(node, pred)

    def insert(node, key, search):
        keys[node] = key
        left[node] = right[node] = nil
        p = WINDOW + 1 + key[0]
        branch = right
        best, length = 0, 2
        while branch[p] != nil:
            p = branch[p]
            other = keys[p]
            if key == other:
                # A full match replaces the older copy.
                left[node], right[node] = left[p], right[p]
                parent[left[node]] = parent[right[node]] = node
                transplant(p, node)
                return p, LOOKAHEAD
            if search and key[:length + 1] == other[:length + 1]:
                best = p
                length += 1
                while key[length] == other[length]:
                    length += 1
            branch = left if key < other else right
        branch[p] = node
        parent[node] = p
        return best, length

    # At EOF the lookahead retains old window bytes. They affect which
    # match is selected even though the emitted length stops at EOF.
    buf = bytes(WINDOW) + bytes(data)
    buf += buf[len(data):len(data) + LOOKAHEAD]
    for i in range(1, LOOKAHEAD + 1):
        insert(START - i, buf[WINDOW - i:WINDOW - i + LOOKAHEAD], False)
    next_token = bit = 0
    for i, byte in enumerate(data):
        if i:
            remove((i - 1) % WINDOW)
        pos, length = insert((START + i) % WINDOW, buf[WINDOW + i:WINDOW + i + LOOKAHEAD], i == next_token)
        if i != next_token:
            continue
        if bit == 0:
            flag = len(out)
            out.append(0)
        length = min(length, len(data) - i)
        if length < 3:
            out[flag] |= 1 << bit
            out.append(byte)
            length = 1
        else:
            out.extend((pos & 255, (pos >> 8) | ((length - 3) << 2)))
        bit = (bit + 1) % 8
        next_token += length
    out.extend(bytes(-len(out) % 4))
    return bytes(out)
