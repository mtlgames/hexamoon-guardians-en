"""Speech in the movies: every distinct .STR of both discs to work/asr/<model>/<movie>.tsv (start, end, no-speech,
Japanese).

    work/venv-asr/Scripts/python -X utf8 tools/transcribe.py turbo|kotoba|windows [MOVIE ...]   needs faster-whisper, ffmpeg
    work/venv-asr/Scripts/python -X utf8 tools/transcribe.py cues turbo|kotoba [CUE_ID ...]    hear the lines of script/movies.tsv again

"windows" is turbo on overlapping 10 s pieces with the game's names as a hint (which it may also invent). Two models, so that lines only one of them hears stand out; large-v3 itself needs more free memory than this PC has.
VAD stays off: with it, short shouts over music go missing. So expect invented lines in silences and check by eye.
"""
import hashlib
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work/asr"
MODELS = {"turbo": "large-v3-turbo", "kotoba": "kotoba-tech/kotoba-whisper-v2.0-faster", "windows": "large-v3-turbo"}
WINDOW, HOP, RATE = 10, 6, 16000  # seconds; "windows" finds lines after a silence, which a 30 s window drops
HINT = ("大地、ミューズ、ディアナ、アルテミス、ルーン、セレン、カグヤ、睦、台場、葦浦君、ドルガイヤー、ドラゴンガイヤー、ザグレウス、オシリウス、"
        "オルフェウス、ペンテウス、アクタイオン、ドラグーン、アコレイド、トライアース、ヘキサムーンのプリンセスが命ずる。目覚めよ！")
SYNC =b"\0" + b"\xff" * 10 + b"\0" + b"\0\0\0\2"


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


def loaded():
    site = Path(sys.prefix) / "Lib/site-packages/nvidia"
    for lib in site.glob("*/bin"):
        os.add_dll_directory(str(lib))
        os.environ["PATH"] = f"{lib};{os.environ['PATH']}"
    from faster_whisper import WhisperModel
    return WhisperModel


def main(which, names):
    OUT.mkdir(parents=True, exist_ok=True)
    WhisperModel = loaded()
    import numpy as np
    import wave
    model = WhisperModel(MODELS[which], device="cuda", compute_type="int8_float16")
    (OUT / which).mkdir(exist_ok=True)
    for name, path in movies():
        tsv = OUT / which / f"{name}.tsv"
        if names and name not in names or tsv.exists():
            continue
        audio = wav(name, path)
        if not audio:
            print(f"{name}: no audio stream", flush=True)
            continue
        with wave.open(str(audio)) as w:  # not the path: this PyAV rejects faster-whisper's own call
            samples = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        rows = []
        for at in range(0, max(1, len(samples) - 3 * RATE), HOP * RATE) if which == "windows" else [0]:
            part = samples[at:at + WINDOW * RATE] if which == "windows" else samples
            segments, _ = model.transcribe(part, language="ja", vad_filter=False, condition_on_previous_text=False,
                                           initial_prompt=HINT if which == "windows" else None)
            rows += [f"{at / RATE + s.start:.2f}\t{at / RATE + s.end:.2f}\t{s.no_speech_prob:.2f}\t{s.text.strip()}"
                     for s in segments]
        tsv.write_text("".join(r + "\n" for r in rows), encoding="utf-8", newline="\n")
        print(f"{name}: {len(rows)} lines", flush=True)


def cues(which, names):
    """What a model hears at each line of script/movies.tsv, without a name hint, on five crops around it: a reading that
    several crops and both models give is no invention. To work/asr/cues_<model>.tsv: id, Japanese, then crop=text. One
    process per model (a second model in the same process crashed), so the two can run side by side."""
    import csv
    ears = loaded()(MODELS[which], device="cuda", compute_type="int8_float16")
    import numpy as np
    import wave
    with (ROOT / "script/movies.tsv").open(encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE) if not names or r["id"] in names]
    with (OUT / f"cues_{which}.tsv").open("w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            with wave.open(str(next(OUT.glob(f"d?_{r['movie'].replace('/', '_')}.wav")))) as w:
                samples = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
            start, end, heard = float(r["start"]), float(r["end"]), []
            for before, after in ((0, 0), (.3, .3), (.8, .8), (1.5, .5), (.5, 2)):
                part = samples[int(max(0, start - before) * RATE):int((end + after) * RATE)]
                part = part * (.9 / max(.01, float(abs(part).max())))
                segments, _ = ears.transcribe(part, language="ja", vad_filter=False, condition_on_previous_text=False)
                heard.append(f"-{before}+{after}={' '.join(s.text.strip() for s in segments)[:60]}")
            f.write("\t".join((r["id"], r["jp"], *heard)) + "\n")
            f.flush()
    print(f"{len(rows)} lines to {f.name}", flush=True)


if __name__ == "__main__":
    cues(sys.argv[2], sys.argv[3:]) if sys.argv[1] == "cues" else main(sys.argv[1], sys.argv[2:])
