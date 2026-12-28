"""Repeated lines whose English has drifted: the same Japanese beside the same neighbour, translated differently.

    python -X utf8 tools/copies.py

Branches repeat whole exchanges, so a fix to one copy must reach the others. Prints each pair and the count. A pair can be
right as it stands (another listener, another scene): judge each one, this is a list and not a gate.
"""
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHORTEST = 6  # letters; shorter lines are cries and nods that change with the scene


def drifted():
    seen = defaultdict(list)
    for path in sorted((ROOT / "script").glob("*.json")):
        rows = json.loads(path.read_text(encoding="utf-8"))
        rows = rows if isinstance(rows, list) else rows["entries"]
        for i, row in enumerate(rows):
            if row.get("en"):
                near = [rows[j]["jp"] if 0 <= j < len(rows) else "" for j in (i - 1, i + 1)]
                seen[row["jp"]].append((row["id"], near, row["en"]))
    for jp, uses in seen.items():
        if len(re.sub(r"\{.*?\}|\W", "", jp)) < SHORTEST:
            continue
        first, near, en = uses[0]
        for other, beside, text in uses[1:]:
            if text != en and (beside[0] == near[0] or beside[1] == near[1]):
                yield jp, first, en, other, text


if __name__ == "__main__":
    found = list(drifted())
    for jp, first, en, other, text in found:
        print(f"{jp}\n   {first}\t{en}\n   {other}\t{text}")
    print(f"{len(found)} repeated lines translated differently")
