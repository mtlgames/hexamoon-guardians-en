"""The script as a compact read-through: one window per line, `Speaker: row / row`, repeated lines at every use.

    python -X utf8 tools/readable.py [--lang en] [--out work/read]      one <record>_<scene>.txt per script file
"""
import argparse
import json
from pathlib import Path
import re

import extract
import speakers


def windows():
    """{record: [(window number, [(row, id, speaker)])]} in code order, from docs/re/speakers.tsv."""
    found = {}
    for line in speakers.OUT.read_text(encoding="utf-8").splitlines()[1:]:
        key, who, places = line.split("\t")
        for place, said in zip(places.split(), who.split("|")):
            window, row = place.rsplit(":", 1)
            record, number = window.split(".")
            found.setdefault(record, {}).setdefault(int(number), []).append((int(row), key, said))
    return {r: [(n, sorted(w[n])) for n in sorted(w)] for r, w in found.items()}


def told(entry):
    """False for parser data: standalone commands and the unused scene 2004 (docs/re/extraction.md)."""
    return entry["status"] != "data"


def order(record, rows, movies=None):
    """[(row, speaker, first row of its window)]: windows in code order, then rows no code reference places.
    movies: movies.cues()[record], movie lines to put after the windows they are played after."""
    by_id, movies = {r["id"]: r for r in rows if told(r)}, movies or {}

    def played(after):
        return ((r, r["speaker"], True) for r in movies.get(after, []))
    placed = set()
    yield from played(0)
    for number, window in windows().get(record, []):
        for n, (_, key, who) in enumerate(window):
            placed.add(key)
            yield by_id[key], who, n == 0
        yield from played(number)
    for key, r in by_id.items():
        if key not in placed:
            yield r, "?", True
    yield from played("end")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lang", default="jp")
    p.add_argument("--out", type=Path, default=extract.ROOT / "work/read")
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    for path in sorted(extract.SCRIPT.glob("*.json")):
        out = []
        for r, who, first in order(path.stem.split("_")[0], json.loads(path.read_text(encoding="utf-8"))):
            if r["box"] == "diagnostic":
                continue
            text = re.sub(r"\{\w+\}", "", r[a.lang].replace("{br}", " / "))
            if first or not out:
                out.append(f"{who}: {text}")
            else:
                out[-1] += " / " + text
        if out:
            (a.out / f"{path.stem}.txt").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
