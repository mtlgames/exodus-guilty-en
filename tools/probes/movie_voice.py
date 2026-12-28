"""Optional local XA speech survey. Run via uv run --with faster-whisper python -X utf8 tools/probes/movie_voice.py."""
import subprocess
import sys
import wave
import numpy as np
from pathlib import Path

from faster_whisper import WhisperModel

out = Path("work/voice")
out.mkdir(parents=True, exist_ok=True)
model = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=4, local_files_only=True)
for src in sorted(Path("work/disc/tree").rglob("*.STR")):
    if src.stat().st_size % 2336:
        print(src.stem, "data track only")
        continue
    raw, wav = out / "raw.str", out / (src.stem + ".wav")
    subprocess.run([sys.executable, "tools/skillrun.py", "str2352.py", src, raw], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "psxstr", "-i", raw,
                    "-map", "0:a:0", "-ac", "1", "-ar", "16000", wav], check=True)
    with wave.open(str(wav)) as f:
        samples = np.frombuffer(f.readframes(f.getnframes()), dtype="<i2").astype("float32") / 32768
    segments, info = model.transcribe(samples, language="ja", vad_filter=False,
                                      condition_on_previous_text=False, beam_size=3)
    print(src.stem, round(info.duration, 2), flush=True)
    for s in segments:
        print(f"  {s.start:.2f}-{s.end:.2f} {s.avg_logprob:.2f} {s.text}", flush=True)
