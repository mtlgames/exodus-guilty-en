"""Which movies have speech: Silero voice detection (in faster-whisper) over each XA track decoded by movie_voice.py.

uv run --with faster-whisper python -X utf8 tools/probes/movie_speech.py   (after movie_voice.py wrote work/voice/)
"""
import wave
from pathlib import Path

import numpy as np
from faster_whisper.vad import VadOptions, get_speech_timestamps

for path in sorted(Path("work/voice").glob("*.wav")):
    with wave.open(str(path)) as f:
        samples = np.frombuffer(f.readframes(f.getnframes()), dtype="<i2").astype("float32") / 32768
    spans = get_speech_timestamps(samples, VadOptions(min_speech_duration_ms=300))
    total = sum(s["end"] - s["start"] for s in spans) / 16000
    print(f"{path.stem}\t{len(samples) / 16000:.1f} s\tspeech {total:.1f} s\t",
          " ".join(f"{s['start'] / 16000:.1f}-{s['end'] / 16000:.1f}" for s in spans))
