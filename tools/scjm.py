"""SCJM scenario scripts (the *.SBN files, after sdlz.decompress).

Header, 9 u32 words: "SCJM", size, h2=0x20, code end, string pool start, names pool start, tail start, code start.
Code: instruction = op u8, types u8 (four 2-bit operand types, low bits first), then each operand:
type 1 or 2 = u16, type 3 = a nested instruction, type 0 = nothing (decoder of the types byte at 0x8001FB08).
Both pools hold u16 length + NUL-terminated Shift-JIS records, addressed by the record's offset from the pool start.
"""
import struct


class Script:
    def __init__(self, data):
        if data[:4] != b"SCJM":
            raise ValueError("not an SCJM script")
        self.data = data
        (_, self.size, self.h2, self.code_end, self.text_start, self.names_start,
         self.tail_start, self.code_start) = struct.unpack_from("<8I", data, 0)

    def pool(self, start, end):
        """[(record offset from pool start, string bytes without NUL)] of u16 length + NUL-terminated records.

        The pool ends at the first zero length (the sections are 4-byte aligned).
        """
        out, pos = [], start
        while pos + 2 <= end:
            n = struct.unpack_from("<H", self.data, pos)[0]
            if not n:
                break
            s = self.data[pos + 2:pos + 2 + n]
            if pos + 2 + n > end or not s.endswith(b"\0"):
                raise ValueError(f"bad pool record at {pos:#x}")
            out.append((pos - start, s[:-1]))
            pos += 2 + n
        return out

    def texts(self):
        return self.pool(self.text_start, self.names_start)

    def names(self):
        return self.pool(self.names_start, self.tail_start)

    def instruction(self, pos):
        """(op, types, operands, next pos); an operand is (type, value, file pos) or (3, instruction, pos)."""
        op, types = self.data[pos], self.data[pos + 1]
        at, operands = pos + 2, []
        for i in range(4):
            kind = types >> (2 * i) & 3
            if kind in (1, 2):
                operands.append((kind, struct.unpack_from("<H", self.data, at)[0], at))
                at += 2
            elif kind == 3:
                sub = self.instruction(at)
                operands.append((kind, sub, at))
                at = sub[3]
        return op, types, operands, at

    def code(self):
        pos = self.code_start
        while pos < self.code_end:
            ins = self.instruction(pos)
            yield pos, ins
            pos = ins[3]
