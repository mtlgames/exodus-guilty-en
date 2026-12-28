import io
import random
import struct

import pytest

import build
import cdimg
import sdlz


@pytest.mark.slow
def test_identity_build():
    if not build.SOURCE.is_file():
        pytest.skip("no original disc in rom/")
    build.build(identity=True)


@pytest.mark.parametrize("raw, tokens", [
    (bytes(66), "00 7c ff 00"),  # maximum length, zero-initialized window
    (b"abcabcabcabc", "07 61 62 63 be 1b 00 00"),  # overlapping match
    (b"ABC1ABC2ABC3ABC", "af 41 42 43 31 be 03 32 be 03 33 00 be 03 00 00"),  # tied matches
])
def test_sd_encoding(raw, tokens):
    encoded = b"!SD!" + struct.pack("<I", len(raw)) + bytes.fromhex(tokens)
    assert sdlz.compress(raw) == encoded
    assert sdlz.decompress(encoded) == raw


def test_sd_window_wrap():
    rng = random.Random(17)
    for raw in (b"", b"a", b"ab", bytes(4000), rng.randbytes(5000), rng.randbytes(800) * 5):
        encoded = sdlz.compress(raw)
        assert len(encoded) % 4 == 0
        assert sdlz.decompress(encoded) == raw


def test_archive_relocation():
    exe = bytearray(cdimg.TABLE + 3 * cdimg.REC)
    struct.pack_into("<16sII16sII", exe, cdimg.TABLE, b"A.SBN", 0, 1, b"B.TIM", 1, 1)
    img = io.BytesIO()
    a = b"x" * 2049
    b = b"y" * 2048
    cdimg.pack(exe, img, [("A.SBN", a), ("B.TIM", b)])
    assert img.getvalue() == a + b"\x55" * 2047 + b
    assert cdimg.entries(exe) == [(cdimg.TABLE, "A.SBN", 0, 2049), (cdimg.TABLE + 24, "B.TIM", 2, 2048)]


@pytest.mark.parametrize("changed", [b"abX", b"ab", b"abcd"])
def test_identity_rejects_changed_bytes_or_size(tmp_path, changed):
    original, rebuilt = tmp_path / "original", tmp_path / "rebuilt"
    original.write_bytes(b"abc")
    rebuilt.write_bytes(changed)
    with pytest.raises(ValueError, match="disc differs"):
        build.verify_image(original, rebuilt)
