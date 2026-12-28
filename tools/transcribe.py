"""Speech in the movies: every distinct .STR of both discs to work/asr/<movie>.tsv (start, end, no-speech, Japanese).

    work/venv-asr/Scripts/python -X utf8 tools/transcribe.py [MOVIE ...]     needs faster-whisper and ffmpeg

VAD stays off: with it, short shouts over music go missing. So expect invented lines in silences and check by eye.
"""
import hashlib
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work/asr"
SYNC = b"\0" + b"\xff" * 10 + b"\0" + b"\0\0\0\2"


def movies():
    seen = set()
    for disc in (1, 2):
        for path in sorted((ROOT / f"work/disc{disc}/tree").glob("*/*.STR")):
            digest = hashlib.sha1(path.read_bytes()).digest()
            if digest not in seen:
                seen.add(digest)
                yield f"d{disc}_{path.parent.name}_{path.stem}", path


def wav(name, path):
    out = OUT / f"{name}.wav"
    if not out.exists():
        data = path.read_bytes()
        full = OUT / f"{name}.str"
        full.write_bytes(b"".join(SYNC + data[p:p + 2336] for p in range(0, len(data), 2336)))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "psxstr", "-i", full, "-vn", "-ac", "1", "-ar", "16000", out])
        full.unlink()
    return out if out.exists() else None


def main(names):
    OUT.mkdir(parents=True, exist_ok=True)
    site = Path(sys.prefix) / "Lib/site-packages/nvidia"
    for lib in site.glob("*/bin"):
        os.add_dll_directory(str(lib))
        os.environ["PATH"] = f"{lib};{os.environ['PATH']}"
    from faster_whisper import WhisperModel
    import numpy as np
    import wave
    model = WhisperModel("large-v3", device="cuda", compute_type="int8_float16")
    for name, path in movies():
        if names and name not in names or (OUT / f"{name}.tsv").exists():
            continue
        audio = wav(name, path)
        if not audio:
            print(f"{name}: no audio stream", flush=True)
            continue
        with wave.open(str(audio)) as w:  # not the path: this PyAV rejects faster-whisper's own call
            samples = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        segments, _ = model.transcribe(samples, language="ja", vad_filter=False, condition_on_previous_text=False)
        rows = [f"{s.start:.2f}\t{s.end:.2f}\t{s.no_speech_prob:.2f}\t{s.text.strip()}" for s in segments]
        (OUT / f"{name}.tsv").write_text("".join(r + "\n" for r in rows), encoding="utf-8", newline="\n")
        print(f"{name}: {len(rows)} lines", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
