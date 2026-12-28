"""What became of every Critical and Important review finding (docs/review/findings.tsv), checked against the reports.

    python -X utf8 tools/findings.py          exit 1 unless every report of docs/review/reports.tsv is there, unchanged
                                              and complete, and each finding in it is `fixed` or `dismissed` in the ledger
    python -X utf8 tools/findings.py draft    adds what is missing: reports found in work/, and findings, as `fixed` when
                                              the suggested English is in the script, else `open` for you to settle
    python -X utf8 tools/findings.py record [REASON]   after a text change: writes the chapters again, their manifest and
                                              a verdict each. Changed lines need a review (tools/review.py changes) or a REASON

Ledger columns: report, key (hash of the finding), level, outcome, record.
  fixed      record: `id: English` for each corrected row, joined by " | ". It must still be the script's English: after a
             later edit of such a row, read the finding again and bring the record up to date.
  dismissed  record: why this finding is turned down, specific to it.
Two review rounds per chapter are the limit (docs/decisions.md D16): this file settles findings, it asks for no new round.
"""
import csv
import hashlib
import json
from pathlib import Path
import re
import sys

import movies
import review_fixes

ROOT = Path(__file__).resolve().parents[1]
REPORTS, LEDGER = ROOT / "docs/review/reports.tsv", ROOT / "docs/review/findings.tsv"
FOLDERS = {"batch": "work/review", "round1": "work/qa/story/round1", "round2": "work/qa/story/reports",
           "changes": "work/qa/story/changes_reports"}
HEAD = ["report", "key", "level", "outcome", "record"]
NONE = re.compile(r"\W*(none|no (critical|important)?\s*(issues|findings)?)\b", re.I)


def path_of(name):
    kind, stem = name.split("/")
    return ROOT / FOLDERS[kind] / f"{stem}.md"


def english():
    """{id: English} of the script files and the movie subtitles."""
    out = {r["id"]: r["en"] for p in (ROOT / "script").glob("*.json") for r in json.loads(p.read_text(encoding="utf-8"))}
    return out | {r["id"]: r["en"] for r in movies.table(movies.CUES)}


def rows(path):
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE))[1:]


def write(path, head, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join("\t".join(r) + "\n" for r in [head, *body]), encoding="utf-8", newline="\n")


def serious(text):
    """[(key, level, finding)] of a report."""
    found = [(level, line) for level, line in review_fixes.findings(text)
             if level in ("Critical", "Important") and not NONE.match(line)]
    return [(hashlib.sha1(line.encode()).hexdigest()[:10], level, line) for level, line in found]


def unread(text):
    """Why a report cannot be trusted as read: cut off, or its verdict and its findings disagree."""
    verdict, level = re.search(r"^#+ *Assessment\s*(.*)", text, re.S | re.M), None
    if not verdict or not verdict[1].strip():
        return "no Assessment: missing or cut off"
    for line in text.splitlines():
        if line.startswith("#"):
            level = line.strip("# ").split(" ")[0]
        elif level in ("Critical", "Important") and re.match(r"\S", line) \
                and not re.match(r"(-|\d+\.)\s", line) and not NONE.match(line):
            return f"a line under {level} is not in the one-bullet form: {line[:80]}"
    if re.match(r"\W*(needs fixes|issue)", verdict[1], re.I) and not list(review_fixes.findings(text)):
        return "asks for fixes, but no finding could be read from it"
    return ""


def digest(path):
    return hashlib.sha1(path.read_bytes()).hexdigest()


def names_in_work():
    return [f"{kind}/{p.stem}" for kind, folder in FOLDERS.items() for p in sorted((ROOT / folder).glob("*.md"))
            if kind != "batch" or re.fullmatch(r"b\d{3}", p.stem)]


def check(names=None):
    """Problems, and a line that says what was checked. names: reports that must be listed besides."""
    listed = {r[0]: r[1] for r in rows(REPORTS)}
    ledger, now, bad, seen = rows(LEDGER), english(), [], set()
    bad += [f"{n}: not in {REPORTS.name}" for n in sorted(set(names or []) - set(listed))]
    if not listed:
        bad.append(f"{REPORTS.name} lists no reports")
    settled = {}
    for n, row in enumerate(ledger, 2):
        if len(row) != 5 or not all(row):
            bad.append(f"{LEDGER.name}:{n}: 5 filled columns wanted")
        else:
            settled[row[0], row[1]] = row
    for name, sha in listed.items():
        path = path_of(name)
        if not path.exists():
            bad.append(f"{name}: the report is missing")
            continue
        text = path.read_text(encoding="utf-8")
        if digest(path) != sha:
            bad.append(f"{name}: the report changed after it was listed")
        if why := unread(text):
            bad.append(f"{name}: {why}")
        for key, level, line in serious(text):
            seen.add((name, key))
            row = settled.get((name, key))
            if not row or row[3] not in ("fixed", "dismissed"):
                bad.append(f"{name} {key}: {level} finding not settled: {line[:160]}")
            elif row[3] == "dismissed" and len(row[4].split()) < 6:
                bad.append(f"{name} {key}: dismissed without a specific reason")
            elif row[3] == "fixed":
                pairs = [p.split(": ", 1) for p in row[4].split(" | ")]
                if any(len(p) != 2 for p in pairs):
                    bad.append(f"{name} {key}: record `id: English` wanted")
                    continue
                bad += [f"{name} {key}: {i} is no longer {en!r} but {now.get(i)!r}" for i, en in pairs if now.get(i) != en]
    bad += [f"{LEDGER.name}: {name} {key}: no such finding" for name, key in sorted(set(settled) - seen)]
    fixed = sum(r[3] == "fixed" for r in settled.values())
    return bad, f"{len(listed)} review reports, {len(seen)} Critical or Important findings: {fixed} fixed, " \
                f"{len(settled) - fixed} dismissed with a reason"


def draft():
    listed = {r[0]: r[1] for r in rows(REPORTS)}
    new = [n for n in names_in_work() if n not in listed]
    write(REPORTS, ["report", "sha1"], [[n, s] for n, s in listed.items()] + [[n, digest(path_of(n))] for n in new])
    now, ledger = english(), rows(LEDGER)
    order, have, added = {k: n for n, k in enumerate(now)}, {(r[0], r[1]) for r in ledger}, 0
    for name in (r[0] for r in rows(REPORTS)):
        for key, level, line in serious(path_of(name).read_text(encoding="utf-8")):
            if (name, key) in have:
                continue
            _, pairs = review_fixes.suggestion(line, order)
            done = pairs and all(now.get(i) == en for i, en in pairs)
            ledger.append([name, key, level, "fixed" if done else "open",
                           " | ".join(f"{i}: {en}" for i, en in pairs) if done else line.replace("\t", " ")])
            added += 1
    write(LEDGER, HEAD, ledger)
    print(f"{len(new)} reports and {added} findings added, {sum(r[3] == 'open' for r in ledger)} open")


def record(reason):
    """Chapters as they are now become the reviewed ones. Lines nobody reviewed in this wording need a reason."""
    import shutil
    import subprocess
    import batches
    import review
    from skill import SKILL
    if bad := check()[0]:
        print("\n".join(bad))
        return 1
    story, qa = review.STORY, [sys.executable, "-X", "utf8", f"{SKILL}/scripts/qa_gate.py"]
    if batches.chapters(ROOT / "docs/synopsis.md", story / "chapters"):
        return 1
    ledger, notes, loose = rows(LEDGER), {}, []
    for path in sorted((story / "chapters").glob("*.txt")):
        old = set(review.told(story / "reviewed" / path.name))
        shown = [p for p in (story / "changes").glob(f"{path.stem}*.txt")
                 if (story / "changes_reports" / f"{p.stem}.md").exists()]
        read = {b for p in shown for b in review.told(p)}
        new = [b for b in review.told(path) if b not in old]
        late = sorted({b.split(" ")[1] for b in new if b not in read})
        loose += late
        count = {o: sum(r[3] == o for r in ledger if r[0].split("/")[1].startswith(path.stem)) for o in ("fixed", "dismissed")}
        notes[path.stem] = f"two rounds; Critical and Important findings: {count['fixed']} fixed, {count['dismissed']} dismissed " \
            "(docs/review/findings.tsv)" + ("; new and changed lines reviewed on their own" if shown else "") \
            + (f"; changed after that: {' '.join(late)}: {reason}" if late else "") \
            + f"; chapter text {digest(path)[:8]}"  # qa_gate takes a verdict that reads the same as the last one for the old one
    if loose and not reason:
        print(f"{len(loose)} lines were not reviewed in this wording: review them (tools/review.py changes) or give the reason:\n"
              + " ".join(loose))
        return 1
    subprocess.run([*qa, "init", "work/qa/story/manifest.tsv", "work/qa/story/chapters", "--glob", "*.txt"], cwd=ROOT, check=True)
    for stem, note in notes.items():
        (story / "verdicts" / f"{stem}.tsv").write_text(f"{stem}\tfixed\t{note}\n", encoding="utf-8", newline="\n")
        shutil.copy2(story / "chapters" / f"{stem}.txt", story / "reviewed" / f"{stem}.txt")
    return subprocess.run([*qa, "check", "work/qa/story/manifest.tsv", "work/qa/story/verdicts"], cwd=ROOT).returncode


def main():
    if sys.argv[1:] == ["draft"]:
        return draft()
    if sys.argv[1:2] == ["record"]:
        return record(" ".join(sys.argv[2:]))
    bad, line = check()
    print("\n".join(bad + [line]))
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
