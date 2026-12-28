"""The phase 6 gate: every line, picture and movie subtitle is in English and reviewed. Exit 0 only when all hold.

    python -X utf8 tools/phase6_check.py

- script: `batches.py lint` (every Japanese line has English and passes the checks), a batch review for every batch;
- story pass: a current ok/fixed verdict for every chapter (work/qa/story, `qa_gate.py check`);
- pictures: every row number of the survey table in docs/re/graphics.md is redrawn by gfx/*.json or tools/gfx_plates.py,
  or carries a "keep" reason; all of them are drawn again here, and each file must differ from the original at its size;
- movies: script/movies.tsv is well formed, inside each movie's running time, and drawable by the game's font.
"""
import csv
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import latin
from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
PLATES = {88: "0088_9800", 1253: "1417_9999"}  # tools/gfx_plates.py
SECTORS = 150  # per second at double speed
WIDEST = 288


def run(*step):
    r = subprocess.run([sys.executable, "-X", "utf8", *map(str, step)], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return f"{Path(step[0]).name} {' '.join(map(str, step[1:2]))}", r.returncode, (r.stdout + r.stderr).strip()


def review_text(path):
    """A review that was cut off leaves an empty or partial file: only one with its Assessment counts."""
    return path.read_text(encoding="utf-8") if path.exists() else ""


def surveyed():
    """Row numbers of the Images table."""
    text = (ROOT / "docs/re/graphics.md").read_text(encoding="utf-8").split("## Images")[1].split("\n## ")[0]
    out = set()
    for line in text.splitlines():
        first = line.split("|")[1].strip() if line.startswith("|") else ""
        if re.fullmatch(r"[\d, -]+", first) and re.search(r"\d", first):
            for part in first.split(","):
                low, _, high = part.strip().partition("-")
                out |= set(range(int(low), int(high or low) + 1))
    return out


def specs():
    for path in sorted((ROOT / "gfx").glob("*.json")):
        yield from json.loads(path.read_text(encoding="utf-8"))["images"]


def pictures():
    files, kept, bad = dict(PLATES), set(), []
    for spec in specs():
        if spec.get("keep"):
            kept.add(spec["row"])
        else:
            files[spec["row"]] = spec["file"]
    bad += [f"picture {n}: neither redrawn nor kept with a reason" for n in sorted(surveyed() - set(files) - kept)]
    for row, name in files.items():
        old, new = ROOT / f"work/unpacked/{name}.bin", ROOT / f"build/gfx/{name}.bin"
        if not new.exists():
            bad.append(f"picture {row}: {new.name} was not drawn")
        elif old.read_bytes() == new.read_bytes() or old.stat().st_size != new.stat().st_size:
            bad.append(f"picture {row}: {new.name} is unchanged or changed size")
    return bad, f"{len(files)} pictures redrawn, {len(kept)} kept with a reason"


def movies():
    path, bad, ends = ROOT / "script/movies.tsv", [], {}
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    for n, row in enumerate(rows[1:], 2):
        if len(row) != 7 or not all(row):
            bad.append(f"movies.tsv:{n}: 7 filled columns wanted")
            continue
        movie, start, end, _, _, _, en = row
        found = [p for p in ROOT.glob(f"work/disc[12]/tree/{movie}.STR")]
        if not found:
            bad.append(f"movies.tsv:{n}: no movie {movie}")
            continue
        start, end = float(start), float(end)
        if not ends.get(movie, 0) <= start < end <= found[0].stat().st_size / 2336 / SECTORS + 1:
            bad.append(f"movies.tsv:{n}: {movie} {start}-{end} overlaps or runs past the movie")
        ends[movie] = end
        if any(c not in latin.GLYPHS for c in en) or latin.width(en) > 2 * WIDEST:
            bad.append(f"movies.tsv:{n}: a character the font lacks, or over two lines")
    return bad, f"{len(rows) - 1} subtitles in {len(ends)} movies"


def main():
    bad = [f"{p.stem}: no batch review" for p in sorted((ROOT / "work/tl").glob("b[0-9][0-9][0-9].tsv"))
           if "Assessment" not in review_text(ROOT / f"work/review/{p.stem}.md")]
    steps = [("tools/batches.py", "lint"), ("tools/gfx_plates.py",),
             (f"{SKILL}/scripts/qa_gate.py", "check", "work/qa/story/manifest.tsv", "work/qa/story/verdicts"),
             *(("tools/gfx.py", p.stem) for p in sorted((ROOT / "gfx").glob("*.json")))]
    with ThreadPoolExecutor(4) as pool:
        for name, code, said in pool.map(lambda s: run(*s), steps):
            print(f"{'ok  ' if not code else 'FAIL'} {name}: {said.splitlines()[-1][:150] if said else ''}", flush=True)
            if code:
                bad.append(f"{name} failed:\n{said[-1500:]}")
    for check in (pictures, movies):
        found, line = check()
        print(f"{'FAIL' if found else 'ok  '} {line}")
        bad += found
    print("\n".join(bad))
    print("phase 6: " + (f"{len(bad)} problems" if bad else "ok"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
