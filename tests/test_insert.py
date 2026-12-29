"""The write audit, the cursor-carry fit and the phase-7 disc comparison (phase-7 review findings)."""
import struct

import pytest

import audit
import cdimg
import fit
import insert
import insert_check
import movie
import sdlz
import scjm
import wrap
from test_extract import scenario


def walk(code, *strings):
    return fit.walk(scjm.Script(scenario(bytes.fromhex(code), list(strings))), [s.decode() for s in strings])


def test_cursor_carries_between_records_until_a_clear():
    first, second = b"a" * 30 + b" ", b"b" * 30 + rb"\c"  # 360 pixels each, in rows of 500
    assert walk("3b02 0000 3b02 0100", first, second) == {1: {"split word", "past the edge"}}
    assert walk("3b02 0000 3b02 0100", first + rb"\c", second) == {}
    assert walk("3b02 0000 3b02 0100", first + rb"\n", second) == {}


def test_a_choice_does_not_clear_the_page():
    assert walk("3b02 0000 6700 0000 3b02 0100", rb"one\ntwo\nthree\n", rb"four\c") == {1: {"below the box"}}


def test_japanese_counts_two_cells_a_character():
    assert insert_check.half_cells("あa\\i12\\c") == "##a\\i12\\c"


def test_every_branch_is_carried():
    # conditional jump over record 1: only the path through it overflows the third row
    code = "3b02 0000 0502 0600 3b02 0100 3b02 0200"
    strings = rb"one\ntwo\n", rb"three\n", rb"four\c"
    assert walk(code, *strings) == {2: {"below the box"}}


def test_book_title_keeps_its_indent():
    title, rest = wrap.fit(" " * 17 + r"- Book of Flames -\nFor endless ages.\c", "book").split(r"\n")
    assert rest == r"For endless ages.\c"
    left = wrap.width(title) - wrap.width(title.strip())
    assert abs(2 * left + wrap.width(title.strip()) - wrap.WIDTH) <= 7  # centred, whatever the spaces in the script
    assert wrap.rows_of(" " * 40 + "- Book of Flames -")[0].startswith(" " * 40)  # counted against the row


def test_one_writer_per_byte():
    log = audit.Log(bytes(16), bytes(16))
    log.put(4, b"\x01\x02", "a")
    log.put(4, b"\x01\x02", "a again")  # a lui shared by two pointers
    with pytest.raises(ValueError, match="overlaps"):
        log.put(5, b"\x03", "b")
    assert log.lines() == ["4 0000 0102 a\n"]


def test_branches_into_overwritten_code_are_found():
    exe = bytearray(0x900)
    struct.pack_into("<I", exe, 0x800, 0x10000003)  # beq zero, zero, +3 -> 0x810
    assert audit.incoming(bytes(exe), [(0x80C, 0x818)], []) != []
    assert audit.incoming(bytes(exe), [(0x810, 0x818)], []) == []  # its first instruction is a fine target
    assert audit.incoming(bytes(exe), [], [(0x810, 0x818)]) != []  # but not of a function taken over


def test_hooks_must_hold_the_expected_instructions():
    original = bytearray((max(audit.HOOKS) - audit.BASE) + 64)
    with pytest.raises(ValueError, match="hook"):
        audit.check_hooks(bytes(original), [])


@pytest.fixture(scope="module")
def disc():
    """(original EXE, the build's English, the EXE it makes, C580.SBN as it is on the disc)."""
    if not cdimg.EXE.is_file():
        pytest.skip("no unpacked disc in work/disc/")
    original = cdimg.EXE.read_bytes()
    english = insert.English(original)
    built = english.executable(bytearray(original))
    with cdimg.IMG.open("rb") as img:
        sector, size = next((s, z) for _, n, s, z in cdimg.entries(original) if n == "C580.SBN")
        img.seek(sector * cdimg.SECTOR)
        script = sdlz.decompress(img.read(size))
    return original, english, built, script


def test_a_zeroed_pointer_is_reported(disc):
    original, english, built, _ = disc
    assert insert_check.pointer_problems(original, built, english)[0] == []
    broken = bytearray(built)
    broken[0x65B18:0x65B1C] = bytes(4)  # EXE_021F0, Kasumi
    problems = insert_check.pointer_problems(original, bytes(broken), english)[0]
    assert len(problems) == 1 and problems[0].startswith("EXE_021F0")


def test_an_untranslated_script_is_reported(disc):
    original, english, _, script = disc
    good = english.script("C580", script)
    assert insert_check.script_problems("C580.SBN", script, good, english) == []
    problems = insert_check.script_problems("C580.SBN", script, script, english)
    assert problems and "not the expected English" in problems[0]


def test_dead_code_is_what_the_audit_takes_over():
    assert len(audit.dead_ranges()) == 1 + len(movie.DEAD)
