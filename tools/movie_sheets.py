"""Contact sheet per FMV (one frame every 2 s) for the text and speech survey.

    python -X utf8 tools/movie_sheets.py work/qa/movies        both discs' STR files, duplicates skipped

Needs ffmpeg on PATH; str2352.py comes from the translate-retro-game skill.
"""
import hashlib
import subprocess
import sys
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parent.parent


def main(outdir):
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    seen = set()
    for disc in (1, 2):
        for movie in sorted((ROOT / "work" / f"disc{disc}" / "tree").glob("*/*.STR")):
            digest = hashlib.sha1(movie.read_bytes()).hexdigest()
            if digest in seen:
                continue
            seen.add(digest)
            name = f"d{disc}_{movie.parent.name}_{movie.stem}"
            raw = out / f"{name}.str"
            subprocess.run([sys.executable, str(Path(SKILL) / "scripts" / "str2352.py"), str(movie), str(raw)], check=True)
            seconds = raw.stat().st_size / 2352 / 150  # the disc plays 150 sectors a second
            tiles = int(seconds // 2) + 1
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-vf",
                            f"fps=0.5,scale=240:-1,tile=5x{(tiles + 4) // 5}", "-frames:v", "1", "-update", "1",
                            str(out / f"{name}.png")], check=True)
            raw.unlink()
            print(name, round(seconds, 1), "s")


if __name__ == "__main__":
    main(sys.argv[1])
