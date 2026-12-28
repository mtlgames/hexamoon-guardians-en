"""The phase 6 gate: every line, picture and movie subtitle is in English and reviewed. Exit 0 only when all hold.

    python -X utf8 tools/phase6_check.py

- script: `batches.py lint` (every Japanese line has English and passes the checks);
- reviews: every report listed in docs/review/reports.tsv is there and complete (all batches, two rounds per chapter), and
  each Critical or Important finding is corrected in the script or dismissed with a reason (`tools/findings.py`);
- story pass: the chapters, written again here from the script, are the very files in the reviewed manifest, and each has
  a current ok/fixed verdict (work/qa/story, `qa_gate.py check`);
- pictures: every row number of the survey table in docs/re/graphics.md is redrawn by gfx/*.json or tools/gfx_plates.py,
  or carries a "keep" reason; all of them are drawn again here, and each file must differ from the original at its size;
- movies: docs/re/movies.tsv lists every movie on the discs, where the code plays it and how many lines are spoken;
  script/movies.tsv has those lines, on screen for a second or more inside the movie's running time, drawable by the
  game's font, with the evidence for each uncertain reading. The chapters above hold them, so they are reviewed too.
"""
import contextlib
import hashlib
import io
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import batches
import findings
import latin
import movies as film
from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
PLATES = {88: "0088_9800", 1253: "1417_9999"}  # tools/gfx_plates.py
SECTORS = 150  # per second at double speed
WIDEST = 288
SHORTEST = 1.0  # seconds a subtitle stays up
STORY = ROOT / "work/qa/story"


def run(*step):
    r = subprocess.run([sys.executable, "-X", "utf8", *map(str, step)], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return f"{Path(step[0]).name} {' '.join(map(str, step[1:2]))}", r.returncode, (r.stdout + r.stderr).strip()


def sha1(path):
    return hashlib.sha1(path.read_bytes()).hexdigest()


def chapters():
    """The script as it is now against the chapter files the verdicts are about."""
    manifest = STORY / "manifest.tsv"
    if not manifest.exists():
        return ["story pass: no manifest"], "0 chapters", []
    reviewed = {Path(r[1]).name: r[2] for r in (line.split("\t") for line in manifest.read_text(encoding="utf-8").splitlines())}
    with tempfile.TemporaryDirectory() as folder:
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            failed = batches.chapters(ROOT / "docs/synopsis.md", Path(folder))
        now = {p.name: sha1(p) for p in Path(folder).glob("*.txt")}
    bad = [f"batches.py chapters failed: {said.getvalue().strip()}"] if failed else []
    bad += [f"{n}: not in the reviewed manifest" for n in sorted(set(now) - set(reviewed))]
    bad += [f"{n}: in the manifest, but the script no longer has this chapter" for n in sorted(set(reviewed) - set(now))]
    bad += [f"{n}: the script changed after the review (tools/review.py changes, then docs/story-reviewer-brief.md)"
            for n in sorted(set(now) & set(reviewed)) if now[n] != reviewed[n]]
    return bad, f"{len(now)} chapters written from the script, {len(now) - len(bad)} as reviewed", sorted(now)


def reviews(names):
    """Every batch and two rounds for every chapter must be among the listed reports."""
    want = [f"batch/{p.stem}" for p in (ROOT / "work/tl").glob("b[0-9][0-9][0-9].tsv")]
    if not want:
        return ["work/tl holds no batches"], "no reviews"
    return findings.check(want + [f"{turn}/{Path(n).stem}" for n in names for turn in ("round1", "round2")])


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
    try:
        listed, cues = {r["movie"]: r for r in film.table(film.INVENTORY)}, film.table(film.CUES)
    except ValueError as e:
        return [str(e)], "movies"
    bad, ends, discs, plays = [], {}, film.files(), film.places()
    spoken = Counter(r["movie"] for r in cues)
    bad += [f"movie {m}: on the discs, not in docs/re/movies.tsv" for m in sorted(set(discs) - set(listed))]
    bad += [f"movie {m}: in the movie tables, not on the discs" for m in sorted((set(listed) | set(spoken)) - set(discs))]
    for movie, r in listed.items():
        if r["discs"] != "+".join(discs.get(movie, [])) or r["plays"] != (" ".join(plays.get(movie, [])) or "-"):
            bad.append(f"movie {movie}: discs or places differ from the discs and the code (tools/movies.py)")
        if r["speech"] not in ("voiced", "none", "song") or (r["speech"] == "voiced") != (int(r["cues"]) > 0):
            bad.append(f"movie {movie}: speech {r['speech']} with {r['cues']} lines")
        if int(r["cues"]) != spoken[movie]:
            bad.append(f"movie {movie}: {r['cues']} spoken lines expected, script/movies.tsv has {spoken[movie]}")
        if r["speech"] == "voiced" and r["plays"] == "-":
            bad.append(f"movie {movie}: voiced, but no scene plays it, so no chapter holds its lines")
    bad += [f"{i}: id used twice" for i, n in Counter(r["id"] for r in cues).items() if n > 1]
    for r in (r for r in cues if r["movie"] in discs):
        movie, start, end = r["movie"], float(r["start"]), float(r["end"])
        size = (ROOT / f"work/disc{discs[movie][0]}/tree/{movie}.STR").stat().st_size
        if not r["id"].startswith(movie.replace("/", "_") + "-"):
            bad.append(f"{r['id']}: the id does not name {movie}")
        if not ends.get(movie, 0) <= start < end <= size / 2336 / SECTORS + 1:
            bad.append(f"{r['id']}: {start}-{end} overlaps the line before or runs past the movie")
        if end - start < SHORTEST - .001:
            bad.append(f"{r['id']}: on screen for {end - start:.1f} s, under {SHORTEST} s")
        if r["heard"] not in ("sure", "likely") or r["heard"] == "likely" and len(r["basis"].split()) < 6:
            bad.append(f"{r['id']}: heard is sure, or likely with its evidence in basis")
        ends[movie] = end
        if any(c not in latin.GLYPHS for c in r["en"]) or latin.width(r["en"]) > 2 * WIDEST:
            bad.append(f"{r['id']}: a character the font lacks, or over two lines")
    return bad, f"{len(listed)} movies listed, {len(cues)} subtitles in {len(ends)} voiced ones"


def main():
    bad = []

    def tell(found, line):
        print(f"{'FAIL' if found else 'ok  '} {line}", flush=True)
        bad.extend(found)
    steps = [("tools/batches.py", "lint"), ("tools/gfx_plates.py",),
             (f"{SKILL}/scripts/qa_gate.py", "check", "work/qa/story/manifest.tsv", "work/qa/story/verdicts"),
             *(("tools/gfx.py", p.stem) for p in sorted((ROOT / "gfx").glob("*.json")))]
    with ThreadPoolExecutor(4) as pool:
        running = [pool.submit(run, *s) for s in steps]  # beside them, what this process checks itself
        found, line, names = chapters()
        tell(found, line)
        tell(*reviews(names))
        tell(*movies())
        for name, code, said in (r.result() for r in running):
            tell([f"{name} failed:\n{said[-1500:]}"] if code else [], f"{name}: {said.splitlines()[-1][:150] if said else ''}")
    tell(*pictures())  # after the pictures are drawn
    print("\n".join(bad))
    print("phase 6: " + (f"{len(bad)} problems" if bad else "ok"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
