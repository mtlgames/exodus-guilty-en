import json
import struct

import pytest

import extract
import scjm


def scenario(code, texts, extra=b""):
    pool = b"".join(struct.pack("<H", len(s) + 1) + s + b"\0" for s in texts) + b"\0\0" + extra
    end = 32 + len(code)
    names = end + 4 + len(pool)
    header = struct.pack("<4s7I", b"SCJM", names + 4, 32, end, end + 4, names, names + 2, 0)
    return header + code + bytes(4) + pool + bytes(4)


def test_stack_operand_does_not_consume_following_message():
    code = bytes.fromhex("6b2e 2400 0000 3b02 0000")
    assert scjm.Script(scenario(code, [b"test"])).text_refs() == [[(0x3B, 40)]]


def test_choice_sublists_and_password_keys_are_indices():
    code = bytes.fromhex("6700 0200 0000 2400 0120 0000 0100 0000 0000 0000"
                         " 0000 0100 0200 0000 0000 0000 8600 0200 0300 0400")
    s = scjm.Script(scenario(code, [b"a", b"b", b"c", b"d", b"e"]))
    assert s.text_refs() == [[(0x67, 36)], [(0x67, 44)], [(0x67, 56)], [(0x86, 68)], [(0x86, 70)]]


@pytest.mark.parametrize("code, extra, error", [
    ("3b02 0100", b"", "outside pool"),
    ("3b02 0000", b"\0", "pool terminator"),
    ("8600 0300 0000", b"", "truncated inline"),
    ("0102 0100 3b02 0000", b"", "invalid code targets"),
    ("6600", b"", "missing or conflicting"),
])
def test_bad_coverage(code, extra, error):
    with pytest.raises(ValueError, match=error):
        scjm.Script(scenario(bytes.fromhex(code), [b"text"], extra)).text_refs()


def test_dump_preserves_translations_and_checks_source(tmp_path):
    source = extract.Extractor("en")
    text = "　……\\c ".encode("cp932")
    source.scenario("A", scenario(bytes.fromhex("3b02 0000 3b02 0100"), [text, text]))
    assert source.files["A"][0]["jp"] == "　……\\c "
    assert source.files["A"][1]["ref"] == "A_0000"
    extract.dump(source.files, tmp_path)
    with pytest.raises(FileExistsError):
        extract.dump(source.files, tmp_path)
    translated = {"A": [dict(row, en="Override") for row in source.files["A"]]}
    dest = tmp_path / "translated"
    extract.dump(translated, dest)
    extract.verify(source.files, dest, "en")
    for key, new in (("jp", "……"), ("ptr", []), ("ref", "B_0000")):
        bad = {"A": [dict(row, **{key: new}) if key in row else row for row in translated["A"]]}
        extract.dump(bad, tmp_path / key)
        with pytest.raises(ValueError, match=key):
            extract.verify(source.files, tmp_path / key, "en")


def test_script_ids_resolve_without_disc():
    ids = {}
    for path in extract.SCRIPT.glob("*.json"):
        for row in json.loads(path.read_text(encoding="utf-8")):
            assert row["id"] not in ids
            ids[row["id"]] = row
    assert len(ids) == 23573 + 233 + 72
    for row in ids.values():
        if "ref" in row:
            assert "jp" in ids[row["ref"]]
        if "pair" in row:
            assert ids[row["pair"]]["pair"] == row["id"]
