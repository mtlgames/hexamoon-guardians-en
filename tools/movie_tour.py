"""Every subtitle of script/movies.tsv on the playing movie: work/qa/tour/movies/<movie>.png (docs/re/debug.md).

    python -X utf8 tools/movie_tour.py

Each movie is played from a cold boot in place of the intro, on a disc that has it. A cue gives two shots, two movie
frames after it starts and in its last frame; a last shot after the movie's last cue shows the picture clean again.
Fails when a shot was not taken.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

import extract
import movies
import subtitles
from skill import SCRIPTS

sys.path.append(SCRIPTS)
from pool import run_cmd, run_pool

ROOT = extract.ROOT
RUNS, SHEETS = ROOT / "work/qa/cover/movies", ROOT / "work/qa/tour/movies"


def main():
    RUNS.mkdir(parents=True, exist_ok=True)
    SHEETS.mkdir(parents=True, exist_ok=True)
    discs = movies.files()
    cues = {}
    for r in movies.table(movies.CUES):
        first, end = (int(float(r[k]) * subtitles.FPS) + 1 for k in ("start", "end"))
        cues.setdefault(r["movie"], []).append((first, end, r))

    def shots(movie):
        out = []
        for i, (first, end, _) in enumerate(cues[movie], 1):
            # the movie's first frames are garbled on screen in the original too (shown before the mode is switched)
            out += [(min(max(first + 2, 6), end - 1), f"c{i:02d}a"), (end - 1, f"c{i:02d}b")]
        return sorted(out)

    def run(movie):
        name = movie.replace("/", "_")
        out = RUNS / name
        for old in out.glob("c*.png"):
            old.unlink()
        at = ",".join(f"{f}:{n}" for f, n in shots(movie))
        args = [sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", str(ROOT / f"build/hexamoon_en_disc{discs[movie][0]}.cue"),
                "--out", str(out), "--debugger", "--frames", "9000", "--timeout", "200",
                "--script", str(ROOT / "tools/debug/warp.lua"), "--script", str(ROOT / "tools/debug/movie.lua"),
                "--var", f"MOVIE={subtitles.number(movie)}", "--var", "SHOTFOR=0", "--var", f"AT='{at}'"]
        status = run_cmd(args, RUNS / f"{name}.log", 200)
        missing = [n for _, n in shots(movie) if not (out / f"{n}.png").exists()]
        if missing:
            print(movie, "exit", status, "no shot of", missing)
        return status or bool(missing)

    done = run_pool(list(cues), run, workers=8)
    for movie, rows in cues.items():
        name = movie.replace("/", "_")
        sheet = Image.new("RGB", (4 * 484, -(-len(rows) // 2) * 390), (64, 0, 64))
        draw = ImageDraw.Draw(sheet)
        for i, (_, _, r) in enumerate(rows):
            x, y = i % 2 * 968, i // 2 * 390
            draw.text((x + 2, y + 1), f"{r['id']} {r['speaker']}", fill=(255, 255, 0))
            for k, side in enumerate("ab"):
                path = RUNS / name / f"c{i + 1:02d}{side}.png"
                if path.exists():
                    sheet.paste(Image.open(path).convert("RGB").resize((480, 360), Image.LANCZOS), (x + k * 484, y + 14))
        sheet.save(SHEETS / f"{name}.png")
    print(done)
    return any(v.startswith("FAIL") for v in done.values())


if __name__ == "__main__":
    sys.exit(main())
