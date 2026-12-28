"""Build a PS1 disc from a verified dump. Use --markers for the engine and width test."""
import argparse
import hashlib
import subprocess
import tempfile
from pathlib import Path

import cdimg
import check_rom
import sdlz

ROOT = check_rom.ROOT
SOURCE = ROOT / "rom/Exodus Guilty (Japan).bin"
OUTPUT = ROOT / "build/exodus_en.bin"


def run_tool(stage, name, *args):
    tools = list((ROOT / "tools/mkpsxiso").glob(f"*/{name}.exe"))
    if len(tools) != 1:
        raise SystemExit(f"Expected one {name}.exe under tools/mkpsxiso/. See AGENTS.md for setup.")
    result = subprocess.run([tools[0], *args], cwd=stage, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode:
        raise SystemExit(f"{name} failed ({result.returncode})\n{result.stdout.decode(errors='replace')}")


def members(exe, img, markers=None, english=None):
    compressed = 0
    edited = []
    for _, name, sector, size in cdimg.entries(exe):
        img.seek(sector * cdimg.SECTOR)
        data = img.read(size)
        if len(data) != size:
            raise ValueError(f"{name}: short read from CD.IMG")
        packed = data.startswith(sdlz.MAGIC)
        raw = old = sdlz.decompress(data) if packed else data
        if name.upper().endswith(".SBN"):
            if markers:
                raw = markers.script(name[:-4], raw)
            elif english:
                raw = english.script(name[:-4], raw)
        elif english:
            raw = english.graphics(name, raw)
        if raw != old:
            edited.append(name)
        if packed:
            rebuilt = sdlz.compress(raw)
            if raw != old and sdlz.decompress(rebuilt) != raw:
                raise ValueError(f"{name}: compression failed")
            if raw == old and rebuilt != data:
                raise ValueError(f"{name}: !SD! round trip changed compressed bytes")
            data = rebuilt
            compressed += 1
        else:
            data = raw
        yield name, data
    if english:
        print(f"Changed {len(edited)} CD.IMG members.", flush=True)
    if compressed != 310:
        raise ValueError(f"expected 310 !SD! streams, found {compressed}")
    print(f"Recompressed {compressed} !SD! streams.", flush=True)


def rebuild_archive(tree, markers=None, translate=False):
    exe_path = tree / cdimg.EXE.name
    img_path = tree / cdimg.IMG.name
    exe = bytearray(exe_path.read_bytes())
    if markers:
        markers.original = bytes(exe)
    english = None
    if translate:
        import gfx
        import insert
        # gfx.py reads its source pictures from here; a member is read before the new CD.IMG replaces the old one.
        cdimg.EXE, cdimg.IMG = exe_path, img_path
        gfx.index()
        english = insert.English(exe)
    count = len(cdimg.entries(exe))
    if count != 2087:
        raise ValueError(f"expected 2087 CD.IMG entries, found {count}")
    tmp = img_path.with_suffix(".new")
    with img_path.open("rb") as src, tmp.open("wb") as dst:
        cdimg.pack(exe, dst, members(exe, src, markers, english))
    tmp.replace(img_path)
    if markers:
        markers.executable(exe)
    elif english:
        exe = english.executable(exe)
        english.log.save()
        print(f"EXE: {english.moved} strings relocated.", flush=True)
    exe_path.write_bytes(exe)
    print(f"Rebuilt {count} CD.IMG members and the EXE index.", flush=True)


def verify_image(original, rebuilt):
    digest = hashlib.sha1()
    offset = 0
    with original.open("rb") as src, rebuilt.open("rb") as dst:
        while True:
            a, b = src.read(1024 * 1024), dst.read(1024 * 1024)
            if a != b:
                first = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
                pos = offset + first
                raise ValueError(f"disc differs at byte {pos:#x} (raw sector {pos // 2352})")
            if not a:
                break
            digest.update(b)
            offset += len(b)
    return digest.hexdigest()


def build(markers=None, identity=False):
    check_rom.check()
    work = ROOT / "work"
    work.mkdir(exist_ok=True)
    # A fresh tree avoids stale inputs and keeps work/disc pristine for extraction and debugging.
    with tempfile.TemporaryDirectory(dir=work, prefix="build-") as folder:
        stage = Path(folder)
        print("Unpacking verified disc...", flush=True)
        run_tool(stage, "dumpsxiso", "-x", "tree", "-s", "layout.xml", SOURCE.with_suffix(".cue"))
        translate = not markers and not identity
        rebuild_archive(stage / "tree", markers, translate)
        image = stage / OUTPUT.name
        cue = image.with_suffix(".cue")
        run_tool(stage, "mkpsxiso", "-y", "-o", image.name, "-c", cue.name, "layout.xml")
        expected = [f'FILE "{image.name}" BINARY', "TRACK 01 MODE2/2352", "INDEX 01 00:00:00"]
        if [line.strip() for line in cue.read_text(encoding="ascii").splitlines()] != expected:
            raise ValueError("unexpected output cue sheet")
        if identity:
            digest = verify_image(SOURCE, image)
        else:
            with image.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha1").hexdigest()
            if markers:
                markers.export()
        OUTPUT.parent.mkdir(exist_ok=True)
        image.replace(OUTPUT)
        cue.replace(OUTPUT.with_suffix(".cue"))
        label = "markers" if markers else "byte-identical" if identity else "English"
        print(f"{OUTPUT.relative_to(ROOT)}: {label} ({OUTPUT.stat().st_size} bytes, SHA-1 {digest})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--identity", action="store_true", help="unpack, repack and compare all bytes")
    mode.add_argument("--markers", action="store_true", help="mark every display slot for width QA")
    args = parser.parse_args()
    if args.markers:
        from markers import Markers
        build(Markers())
    else:
        build(identity=args.identity)
