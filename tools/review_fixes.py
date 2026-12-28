"""Turn review reports into one fix file to vet, and into docs/polish.md rows for what has no ready English.

    python -X utf8 tools/review_fixes.py work/review/b001.md ..  --out work/tl/fix_w1.tsv [--show]

Reads findings of the form "- `id` - gist - problem. Suggested EN: `English`" (also with several ids: one suggestion per
id, in order). Rows whose suggestion fails `batches.py fix --dry` are listed, not written. --show prints every row with
its Japanese, the English now in the script and the suggestion. Nothing is applied: read the list, delete the rows
you disagree with, then `batches.py fix FILE --since none`.
"""
import argparse
import json
from pathlib import Path
import re

import batches

ROOT = Path(__file__).resolve().parents[1]
ID = re.compile(r"(?:\d{4}_\d+|exe)_[0-9A-F]{5}")


def findings(text):
    """(level, finding), its indented sub-points joined on."""
    level, held = None, None
    for line in text.splitlines():
        head = re.match(r"#+\s*(Critical|Important|Minor|Assessment)", line)
        if head or re.match(r"(?:-|\d+\.)\s", line):
            if held:
                yield held
            held = None
        if head:
            level = head[1]
        elif level in ("Critical", "Important", "Minor"):
            if re.match(r"(?:-|\d+\.)\s", line):
                held = level, line.strip()
            elif held and line.strip():
                held = held[0], held[1] + " " + line.strip()
    if held:
        yield held


def clean(english):
    return english.strip().strip("`").replace("’", "'").replace("“", '"').replace("”", '"').replace("…", "...").replace("—", "--")


def full_ids(text, order):
    """Ids in a text, short ones ("02418" after 1496_2020_023F0) completed, "A–B" with every row between."""
    out, last, prefix = [], 0, None
    for m in re.finditer(r"((?:\d{4}_\d+|exe)_)?(?<![0-9A-F])([0-9A-F]{5})\b", text):
        prefix = m[1] or prefix
        key = f"{prefix}{m[2]}"
        if prefix and key in order:
            if out and re.fullmatch(r"`?\s*[–-]\s*`?", text[last:m.start()]) and order[out[-1]] < order[key]:
                names = list(order)
                out += names[order[out[-1]] + 1:order[key]]
            out.append(key)
        last = m.end()
    return list(dict.fromkeys(out))


def suggestion(line, order):
    """[(id, English)] offered by one finding."""
    quoted = re.findall(r"`([^`]+)`", line)
    english = [q for q in quoted if not full_ids("1000_0_" + q if re.fullmatch("[0-9A-F]{5}", q) else q, order)
               and not re.fullmatch(r"(?:(?:\d{4}_\d+|exe)_)?[0-9A-F]{5}(?:[–-].*)?", q) and not re.search("[ぁ-ヶ一-鿿]", q)]
    start = line.find(f"`{english[0]}`") if english else len(line)
    ids = full_ids(line[:start], order)
    named, prefix = [], ids[0].rsplit("_", 1)[0] + "_" if ids else ""
    for n, q in enumerate(quoted[:-1]):  # "`id`: `English`" pairs
        key = q if q in order else prefix + q
        if key in order and quoted[n + 1] in english:
            named.append((key, clean(quoted[n + 1])))
    if len(named) == len(english) and named:
        return ids, named
    offered = [clean(q) for q in english]
    if len(offered) == 1 and len(ids) == offered[0].count(" / ") + 1 > 1:
        offered = offered[0].split(" / ")
    return ids, list(zip(ids, offered)) if len(offered) == len(ids) else []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("reports", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--show", action="store_true")
    args = ap.parse_args()
    script = {r["id"]: r for p in (ROOT / "script").glob("*.json") for r in json.loads(p.read_text(encoding="utf-8"))}
    order = {key: n for n, key in enumerate(script)}
    rows, loose = {}, []
    for report in args.reports:
        for level, line in findings(report.read_text(encoding="utf-8")):
            ids, pairs = suggestion(line, order)
            if not pairs:
                loose.append(f"{level[0]} {report.stem} {line[:400]}")
            for key, english in pairs:
                if key in script and english != script[key]["en"]:
                    rows[key] = (level[0], english, line)
    good, terms = [], batches.glossary()
    batches.show(script, {key: english for key, (_, english, _) in rows.items()})
    for key, (level, english, line) in rows.items():
        entry = script[key]
        if english.count("{br}") == 0 and batches.width_problems(entry, english):  # a second line where there is room
            words = english.split(" ")
            splits = [" ".join(words[:n]) + "{br}" + " ".join(words[n:]) for n in range(len(words) - 1, 0, -1)]
            english = min((s for s in splits if not batches.problems(entry, s, terms)), default=english,
                          key=lambda s: abs(len(s.split("{br}")[0]) - len(s.split("{br}")[1])))
        problems = batches.problems(entry, english, terms)
        if problems:
            loose.append(f"{level} {key} {entry['jp']} | now: {entry['en']} | offered: {english} | {problems}")
            continue
        good.append(f"{key}\t{english}\n")
        if args.show:
            print(f"{level} {key} {entry['jp']}\n    now: {entry['en']}\n    new: {english}")
    args.out.write_text("".join(good), encoding="utf-8", newline="\n")
    print(f"\n{len(good)} rows in {args.out}; {len(loose)} to do by hand:")
    print("\n".join(loose))


if __name__ == "__main__":
    main()
