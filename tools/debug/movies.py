"""Play every captioned movie on the English disc and shoot the middle of each caption (debug/movie.lua).

Usage (repo root, after tools/build.py): python -X utf8 tools/debug/movies.py [MOV.. ]
Shots: work/qa/movie/<MOV>/. One sheet per movie: work/qa/sheets/movie/<MOV>.png.
"""
import pathlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import movie  # noqa: E402
from skill import SKILL  # noqa: E402

SHEETS = ROOT / "work/qa/sheets/movie"
START, PER_FRAME =724, 4.1  # game frame of the movie's first picture, game frames per movie frame


def shoot(name):
    rows = [r for r in movie.rows() if r[0] == name]
    count = int(max(r[2] for r in rows) * movie.FPS) + 30
    shots = [START + int((r[1] + r[2]) / 2 * movie.FPS * PER_FRAME) for r in rows]
    out = ROOT / "work/qa/movie" / name
    for old in out.glob("f*.png"):
        old.unlink()
    log = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/skillrun.py"), "emu.py", "build/exodus_en.cue",
                          "--out", str(out), "--debugger", "--script", "tools/debug/movie.lua", "--var", f"MOVIE='{name}'",
                          "--var", f"COUNT={count}", "--shots", ",".join(map(str, shots)),
                          "--frames", str(shots[-1] + 60)], cwd=ROOT, capture_output=True, text=True)
    if log.returncode:
        raise SystemExit(f"{name}: {log.stdout}{log.stderr}")
    subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/sheet.py", str(out), "--cols", "2", "--div", "1",
                    "--max", "8", "--out", str(SHEETS / f"{name}.png")], cwd=ROOT, check=True)


if __name__ == "__main__":
    names = sys.argv[1:] or sorted({r[0] for r in movie.rows()})
    SHEETS.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(shoot, names))
