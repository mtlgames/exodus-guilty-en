"""Width and format regressions, independent of the original disc and emulator."""
import struct

import pytest

import markers
from scjm import Script


def test_pool_resize_keeps_code_and_resources():
    # One two-byte instruction, no labels, one string and one resource.
    header = struct.pack("<4s7I", b"SCJM", 52, 32, 34, 38, 44, 50, 0)
    s = Script(header + bytes(6) + b"\2\0a\0\0\0\2\0b\0\0\0" + bytes(2))
    for value in (b"", b"over the original length"):
        new = Script(markers.repool(s, [value]))
        assert new.data[32:38] == s.data[32:38]
        assert new.texts() == [(0, value)]
        assert new.names() == [(0, b"b")]
        assert new.data[new.tail_start:] == bytes(2)
    with pytest.raises(ValueError):
        markers.repool(s, [b"a\0b"])


def test_ascii_and_pages():
    key = "A020_0056"
    text = markers.scenario({"id": key}, "dialogue")
    first, second, end = markers.encode(text).split(b"\\c")
    assert len(first) == 150 and len(second) == 16 and not end
    assert first[50:145] == bytes(127 if i == 92 else i for i in range(32, 127))
    assert first[145:] == b"  MWX"
    page = markers.scenario({"id": key}, "book")
    widths = [len(s) for s in markers.drawn(key, "book", page).split(r"\n")]
    assert max(widths) == 50 and len(widths) == 10 and sum(widths) == 240


def test_exe_copies_and_comparison_keys():
    m = markers.Markers()
    data = bytearray(0x83000)
    rows = markers.read("EXE")
    for row in rows:
        pos = row["offset"]
        jp = row["jp"].replace("{lf}", "\n").encode("cp932")
        data[pos:pos + len(jp)] = jp
    m.executable(data)
    for row in rows:
        pos = row["offset"]
        raw = data[pos:pos + row["size"]]
        assert raw.endswith(b"\0")
        if row["box"] in ("era_status", "location"):
            value = raw.rstrip(b"\0")
            assert value == m.places[row["jp"]].encode("ascii")
            assert len(value) % 2 == 0
        if row["status"] == "data":
            assert raw.rstrip(b"\0") == row["jp"].encode("cp932")
    for pos, length in [(0x29C8, 10), (0xC14, 14), (0xC24, 24)]:
        assert data[pos:pos+length+1].index(0) == length


def test_keyboard_indices():
    assert len(set(markers.CELLS)) == 26
    board = bytes(0x68400) + b"".join(bytes((0x82, i)) for i in range(102))
    for word in markers.ANSWERS.values():
        assert len(markers.password(word, board)) == len(word) * 2
    assert markers.password("LAVA", board)[1::2] == bytes([13, 0, 24, 0])
    for word in ("", "TOOLONG", "?", "abc"):
        with pytest.raises(ValueError):
            markers.password(word, board)
