"""SCJM scenario scripts (the *.SBN files, after sdlz.decompress).

Text operands are indices. Pool offsets below locate the original bytes for extraction.
"""
import struct

TEXT_OPS = {0x3B: "dialogue", 0x67: "choice", 0x6E: "location", 0x6F: "book", 0x86: "answer"}


class Script:
    def __init__(self, data):
        if data[:4] != b"SCJM":
            raise ValueError("not an SCJM script")
        self.data = data
        (_, self.size, self.code_start, self.code_end, self.text_start, self.names_start,
         self.tail_start, self.entry) = struct.unpack_from("<8I", data)
        if not (32 == self.code_start <= self.code_end < self.text_start < self.names_start
                < self.tail_start <= self.size == len(data)):
            raise ValueError("invalid SCJM section boundaries")

    def pool(self, start, end):
        """[(record offset from pool start, string bytes without NUL)] of u16 length + NUL-terminated records.

        Both pools end with exactly one zero length, without alignment.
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
        if self.data[pos:end] != b"\0\0":
            raise ValueError(f"missing pool terminator or extra bytes at {pos:#x}")
        return out

    def texts(self):
        return self.pool(self.text_start, self.names_start)

    def names(self):
        return self.pool(self.names_start, self.tail_start)

    def labels(self):
        """Debug symbols between the last instruction and the first text record."""
        pos = self.code_end
        while pos + 4 < self.text_start:
            target, n = struct.unpack_from("<HH", self.data, pos)
            end = pos + 4 + n
            if not n or end > self.text_start or self.data[end - 1]:
                raise ValueError(f"bad label at {pos:#x}")
            yield pos, self.code_start + 2 * target, self.data[pos + 4:end - 1]
            pos = end
        if self.data[pos:self.text_start] != bytes(4):
            raise ValueError(f"bad label terminator at {pos:#x}")

    def instruction(self, pos):
        """Return op, types, stored operands (kind, value, file offset) and next position."""
        op, types = self.data[pos], self.data[pos + 1]
        at, operands = pos + 2, []
        if op in (0x67, 0x86):
            # A choice list has one further list per main option. Each record
            # has three condition words after its index. Answers have only indices.
            stride = 8 if op == 0x67 else 2
            groups = 1
            while groups:
                n = struct.unpack_from("<H", self.data, at)[0]
                at += 2
                if at == pos + 4 and op == 0x67:
                    groups += n
                if at + n * stride > self.code_end:
                    raise ValueError(f"truncated inline list at {pos:#x}")
                for _ in range(n):
                    operands.append((2, struct.unpack_from("<H", self.data, at)[0], at))
                    at += stride
                groups -= 1
            return op, types, operands, at
        # Type 3 uses a computed value and consumes no bytes in the stream.
        for i in range(4):
            kind = types >> (2 * i) & 3
            if kind in (1, 2):
                operands.append((kind, struct.unpack_from("<H", self.data, at)[0], at))
                at += 2
        return op, types, operands, at

    def code(self):
        pos = self.code_start
        while pos < self.code_end:
            ins = self.instruction(pos)
            if ins[3] > self.code_end:
                raise ValueError(f"instruction crosses code end at {pos:#x}")
            yield pos, ins
            pos = ins[3]

    def text_refs(self):
        """Resolve every text operand and check branch and label destinations."""
        refs = [[] for _ in self.texts()]
        targets = {target for _, target, _ in self.labels()}
        boundaries = set()
        for pos, (op, types, args, _) in self.code():
            boundaries.add(pos)
            if op in (1, 5) and types == 2:
                targets.add(self.code_start + 2 * args[0][1])
            if op in TEXT_OPS:
                if types != (0 if op in (0x67, 0x86) else 2):
                    raise ValueError(f"unexpected text instruction at {pos:#x}")
                for _, index, offset in args:
                    if index >= len(refs):
                        raise ValueError(f"text index {index} outside pool at {offset:#x}")
                    refs[index].append((op, offset))
        if targets - boundaries:
            raise ValueError(f"invalid code targets: {targets - boundaries}")
        for index, uses in enumerate(refs):
            if len({op for op, _ in uses}) != 1:
                raise ValueError(f"missing or conflicting references to text {index}")
        return refs
