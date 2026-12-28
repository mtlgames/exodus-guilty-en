import hashlib
import zipfile

import pytest

import release


@pytest.fixture
def disc(tmp_path, monkeypatch):
    monkeypatch.setattr(release, "ROOT", tmp_path)
    for path, data in ((release.ORIGINAL, b"clean"), (release.BUILT, b"English")):
        p = tmp_path / path
        p.parent.mkdir(parents=True)
        p.write_bytes(data)
    (tmp_path / release.ZIP_README).parent.mkdir(parents=True)
    return tmp_path


def test_patch_only(disc):
    patch = disc / "test.xdelta"
    patch.write_bytes(b"patch")
    (disc / release.ZIP_README).write_text("{VERSION} {BASE} {PATCHED}", encoding="utf-8")
    out = disc / "test.zip"
    release.make_zip([patch], out, "1.0")
    with zipfile.ZipFile(out) as z:
        assert z.namelist() == ["test.xdelta", "README.md"]
        assert z.read("test.xdelta") == b"patch"
        text = z.read("README.md").decode()
        assert text.startswith("1.0 5 bytes")
        for data in (b"clean", b"English"):
            assert hashlib.sha1(data).hexdigest() in text
    first = out.read_bytes()
    release.make_zip([patch], out, "1.0")
    assert out.read_bytes() == first


def test_missing_chapter_or_stale_disc(disc):
    story = disc / "work/qa/story"
    story.mkdir(parents=True)
    (story / "manifest.tsv").write_text("01_first\ta\n02_second\tb\n", encoding="utf-8")
    log = disc / "docs/bugs.md"
    first = hashlib.sha1(b"English").hexdigest() + "\n| 01 | a010 | 0003 | Dialogue |\n"
    log.write_text(first, encoding="utf-8")
    assert "chapter 02" in release.playtests(None)
    log.write_text(first + "| 02 | a040 | 0004 | Menu |\n", encoding="utf-8")
    assert release.playtests(None) is None
    (disc / release.BUILT).write_bytes(b"changed")
    assert "another disc" in release.playtests(None)
