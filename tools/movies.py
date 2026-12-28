"""The movies: which exist, which have speech, and where the story plays them (docs/re/movies.tsv, script/movies.tsv).

    python -X utf8 tools/movies.py          every play call in the scripts' code, to compare with docs/re/movies.tsv
    python -X utf8 tools/movies.py --write  its `plays` column again from the code (other columns are kept)

A scene plays movie N with a call of 8004844C, a0 = N (MOVnnnnn.STR). A place is `record.window`: the movie comes after
that window of docs/re/speakers.tsv, `record.0` before the first. The battle engine also picks the BTL movies from the
attack: that place is `exe.end`, and the story files list them after the pre-attack battle lines.
"""
import csv
from pathlib import Path
import sys

import extract
import speakers

ROOT = Path(__file__).resolve().parents[1]
CUES = ROOT / "script/movies.tsv"
INVENTORY = ROOT / "docs/re/movies.tsv"
PLAY = 0x8004844C
FIELDS = ["id", "movie", "start", "end", "speaker", "heard", "jp", "en", "basis"]


def table(path):
    """Rows of a TSV as dicts. A row with a missing or extra column is an error, not a shifted row."""
    with path.open(encoding="utf-8", newline="") as f:
        head, *rows = csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE)
    if short := [n for n, r in enumerate(rows, 2) if len(r) != len(head) or not all(r)]:
        raise ValueError(f"{path.name}: lines {short[:8]}: {len(head)} filled columns wanted")
    return [dict(zip(head, r)) for r in rows]


def files():
    """{movie: [discs]} as they are on the unpacked discs."""
    found = {}
    for disc in (1, 2):
        for path in sorted((ROOT / f"work/disc{disc}/tree").glob("*/*.STR")):
            found.setdefault(f"{path.parent.name}/{path.stem}", []).append(str(disc))
    return found


def calls(data):
    """[(offset, N)] of the play calls: N is set in the call's delay slot or just before it. None: N is worked out at
    run time (the battle scene 20500 reads the attack table at 8006A595; 30001 and 30102 are test menus)."""
    out, a0 = [], None
    for p in range(0, len(data) - 7, 4):
        w, after = extract.word(data, p), extract.word(data, p + 4)
        if w >> 16 == 0x2404:
            a0 = w & 0xFFFF
        elif w >> 16 == 0x3C04:
            a0 = (w & 0xFFFF) << 16
        elif w >> 16 == 0x3484 and a0 is not None:
            a0 |= w & 0xFFFF
        if w >> 26 == 3:
            if 0x80000000 | (w & 0x3FFFFFF) << 2 == PLAY:
                out.append((p, after & 0xFFFF if after >> 16 == 0x2404 else a0))
            a0 = None
    return out


def places():
    """{movie: [record.window]} in story-file order, read from the code; the battle engine plays every BTL movie."""
    import json
    folder = {int(m[-5:]): m for m in files()}  # a number is used in one folder only
    names = speakers.plates((extract.hexa_archive.BIN.parent / "SLPS_026.41").read_bytes())
    out = {}
    for path in sorted(extract.SCRIPT.glob("1*.json")):
        data = (ROOT / f"work/unpacked/{path.stem}.bin").read_bytes()
        found = calls(data)
        if not found:
            continue
        rows, record = json.loads(path.read_text(encoding="utf-8")), path.stem.split("_")[0]
        site = {r["id"]: [int(s.split("+")[1], 16) for s in r["ptr"] if "+" in s] for r in rows}
        used, order = {}, []  # the n-th walk entry of a row is its n-th site in code order
        for key, _, window, _ in speakers.walk(data, extract.code_start(data), rows, names, record):
            n = used[key] = used.get(key, -1) + 1
            order.append((sorted(site[key])[n], window))
        for at, number in found:
            window = max(((p, w) for p, w in order if p < at), default=(0, f"{record}.0"))[1]
            if number in folder:  # the trial hosts' scene asks for movie 80000, which is on neither disc
                out.setdefault(folder[number], []).append(window)
    for movie in folder.values():
        if movie.startswith("BTL"):
            out.setdefault(movie, []).append("exe.end")
    return {m: list(dict.fromkeys(w)) for m, w in out.items()}


def cues():
    """{record: {window number or "end": [story-file rows]}}: every line of every movie at each place it plays."""
    plays, out = {r["movie"]: r["plays"] for r in table(INVENTORY)}, {}
    for r in table(CUES):
        for place in plays[r["movie"]].split():
            if place == "-":
                continue
            record, window = place.split(".")
            sure = "" if r["heard"] == "sure" else f", {r['heard']}: {r['basis']}"
            out.setdefault(record, {}).setdefault(window if window == "end" else int(window), []).append(
                {"id": r["id"], "jp": r["jp"], "en": r["en"], "box": "movie", "status": "done",
                 "speaker": f"{r['speaker']} (movie voice, {r['start']}-{r['end']} s{sure})"})
    return out


def main():
    found = places()
    rows = table(INVENTORY) if INVENTORY.exists() else []
    bad = 0
    for r in rows:
        want = " ".join(found.get(r["movie"], [])) or "-"
        if r["plays"] != want:
            bad += 1
            print(f"{r['movie']}: listed {r['plays']}, code {want}")
            r["plays"] = want
    for movie in sorted(set(found) - {r["movie"] for r in rows}):
        bad += 1
        print(f"{movie}: not listed, code {' '.join(found[movie])}")
    if "--write" in sys.argv and rows:
        INVENTORY.write_text("".join("\t".join(r) + "\n" for r in [list(rows[0])] + [list(r.values()) for r in rows]),
                             encoding="utf-8", newline="\n")
        return 0
    print(f"{len(rows)} movies listed, {bad} differ from the code")
    return bad > 0


if __name__ == "__main__":
    sys.exit(main())
