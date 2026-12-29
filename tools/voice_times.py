"""When each line of script/movies.tsv is really spoken: the voice is parted from the music (HTDemucs), then measured.

    work/venv-sep/Scripts/python -X utf8 tools/voice_times.py [MOVIE ...]     needs demucs, soundfile, ffmpeg, a CUDA GPU

Prints each cue with the voiced stretches near it, as start-end(dB under the movie's loudest voice). A cue starts with
its stretch. The speech models' own times are rounded to whole seconds or to the start of their window, up to 7 s early:
never copy them. Shouts, breaths and music leak in as stretches too, so hear a doubtful one alone (tools/transcribe.py)
and look at the mouths in the movie_tour.py sheets. The voice tracks stay in work/asr/vocals/.
"""
import csv
from pathlib import Path
import subprocess
import sys

from transcribe import OUT as ASR, ROOT, SYNC

OUT = ASR / "vocals"
RATE, STEP = 44100, 441             # samples a second, samples in 10 ms
UNDER, GAP, LEAST = 26, .18, .08    # dB under the loudest that still count, seconds of silence bridged, shortest stretch


def separate(names):
    import soundfile
    import torch
    from demucs.apply import apply_model
    from demucs.pretrained import get_model
    OUT.mkdir(parents=True, exist_ok=True)
    bag = get_model("htdemucs_ft")
    voice = bag.sources.index("vocals")
    model = bag.models[voice].cuda().eval()  # the bag takes its vocals from this one of its four models only
    for name in names:
        full, mix = OUT / "movie.str", OUT / "mix.wav"
        data = next(ROOT.glob(f"work/disc[12]/tree/{name}.STR")).read_bytes()
        full.write_bytes(b"".join(SYNC + data[p:p + 2336] for p in range(0, len(data), 2336)))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "psxstr", "-i", full, "-vn", "-ac", "2", "-ar", str(RATE), mix],
                       check=True, stdin=subprocess.DEVNULL)
        x = torch.from_numpy(soundfile.read(mix, dtype="float32", always_2d=True)[0].T.copy())
        mean, spread = x.mean(), x.mean(0).std() + 1e-8
        with torch.no_grad():
            y = apply_model(model, ((x - mean) / spread)[None], device="cuda", shifts=0)[0, voice]
        soundfile.write(track(name), (y * spread + mean).mean(0).cpu().numpy(), RATE)
        full.unlink()
        mix.unlink()


def track(name):
    return OUT / f"{name.replace('/', '_')}.wav"


def stretches(name):
    """[(start, end, dB)] of the voiced stretches of a movie."""
    import numpy as np
    import soundfile
    x = soundfile.read(track(name), dtype="float32")[0]
    n = len(x) // STEP
    level = 20 * np.log10(np.sqrt((x[:n * STEP].reshape(n, STEP) ** 2).mean(1)) + 1e-6)
    level = np.convolve(level, np.ones(3) / 3, "same")
    top, out = np.percentile(level, 99), []
    for i in np.flatnonzero(level > top - UNDER):
        if out and i - out[-1][1] <= GAP * 100:
            out[-1][1] = i + 1
        else:
            out.append([i, i + 1])
    return [(a / 100, b / 100, level[a:b].max() - top) for a, b in out if b - a >= LEAST * 100]


def main(names):
    with (ROOT / "script/movies.tsv").open(encoding="utf-8", newline="") as f:
        cues = [r for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE) if not names or r["movie"] in names]
    spoken = list(dict.fromkeys(r["movie"] for r in cues))
    separate([m for m in spoken if not track(m).exists()])
    heard = {m: stretches(m) for m in spoken}
    for r in cues:
        start, end = float(r["start"]), float(r["end"])
        near = [f"{a:.2f}-{b:.2f}({db:.0f})" for a, b, db in heard[r["movie"]] if b > start - 1 and a < end + 5]
        print(f"{r['id']:16} {start:6.2f}-{end:6.2f} {r['jp']} | {' '.join(near)}")


if __name__ == "__main__":
    main(sys.argv[1:])
