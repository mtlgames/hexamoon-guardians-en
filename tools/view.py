"""String viewer runs (docs/re/debug.md): every window of the script drawn by the English build itself, on sheets.

    python -X utf8 tools/view.py              all windows: work/qa/tour/view/*.png, logs in work/qa/cover/view/
    python -X utf8 tools/view.py 1494 exe     only these banks' sheets are made again

Windows come from docs/re/speakers.tsv (which rows share a window, whose plate); lines without a window there are shown
in script order, three rows at a time. tools/debug/view.lua draws them from the finished banks of work/en. A job whose
strings, program and Lua did not change is not run again. work/qa/tour/view/index.tsv says which ids each tile shows.
"""
import json
import re
import shutil
import subprocess
import sys
import zlib
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha1
from pathlib import Path

from PIL import Image, ImageDraw

import extract
import insert
import speakers
from skill import SCRIPTS

sys.path.append(SCRIPTS)
from pool import run_cmd, run_pool

ROOT = extract.ROOT
ROM = ROOT / "build/hexamoon_en_disc1.cue"
RUNS, SHEETS = ROOT / "work/qa/cover/view", ROOT / "work/qa/tour/view"
LUA = [ROOT / "tools/debug/warp.lua", ROOT / "tools/debug/view.lua"]
CLEAR = 0x8002EB94                       # opens an empty window, plate unchanged
NO_PLATE = 0x80048EE8
JOBS = 8
CROP = (0, 166, 320, 234)
COLS, ROWS = 2, 11


def code(key):
    """The number textcover.py knows a string by: overlays share addresses, so it is made from the id."""
    return f"{zlib.crc32(key.encode()):08X}"


def rows_of(r):
    return 1 + r["en"].count("{br}")


def bank(key):
    return key.rsplit("_", 1)[0]


def windows():
    """[(name, bank, name routine, [ids])]: every string at least once, no window longer than three rows."""
    # the card title is Shift-JIS for the console's card manager, the game never draws it
    rows = {r["id"]: r for _, rs in insert.script() for r in rs if r["box"] != "card-title"}
    exe = (extract.hexa_archive.BIN.parent / "SLPS_026.41").read_bytes()
    routine = {}
    for a, n in speakers.plates(exe).items():
        routine.setdefault(speakers.name(n), a)
    routine.update({"-": NO_PLATE, "?": NO_PLATE})
    order, who = defaultdict(list), {}
    for line in speakers.OUT.read_text(encoding="utf-8").splitlines()[1:]:
        key, names, places = line.split("\t")
        if key in rows:
            for name, place in zip(names.split("|"), places.split()):
                window, row = place.split(":")
                order[window].append((int(row), key))
                who.setdefault(window, name)
    listed = {key for w in order.values() for _, key in w}
    loose = defaultdict(list)
    for key in rows:
        if key not in listed:
            loose[bank(key)].append(key)
    groups = [(who[w], [k for _, k in sorted(order[w], key=lambda x: x[0])]) for w in order]
    groups += [("-", keys) for keys in loose.values()]
    out, seen, count = [], set(), defaultdict(int)
    for name, keys in groups:
        chunk, used = [], 0
        for key in [*keys, None]:
            need = rows_of(rows[key]) if key else 0
            if chunk and (key is None or used + need > 3):
                if (name, *chunk) not in seen:
                    seen.add((name, *chunk))
                    b = bank(chunk[0])
                    count[b] += 1
                    out.append((f"{b.split('_')[0]}_{count[b]:04d}", b, routine.get(name, NO_PLATE), chunk))
                chunk, used = [], 0
            if key:
                chunk.append(key)
                used += need
    assert {k for w in out for k in w[3]} == set(rows)
    return sorted(out, key=lambda w: w[0]), rows


def addresses():
    lines = (insert.OUT / "addresses.tsv").read_text(encoding="utf8").splitlines()[1:]
    return {k: a for k, a, _ in (x.split("\t") for x in lines)}


def bank_sheets(ws):
    """Text-box crops of one bank at zoom 2, each with its number."""
    w0, h0 = 2 * (CROP[2] - CROP[0]), 2 * (CROP[3] - CROP[1])
    stem = ws[0][1].split("_")[0]
    for old in SHEETS.glob(f"{stem}_s*.png"):
        old.unlink()
    for n in range(0, len(ws), COLS * ROWS):
        part = ws[n:n + COLS * ROWS]
        deep = (len(part) + COLS - 1) // COLS
        sheet = Image.new("RGB", (COLS * (w0 + 6), deep * (h0 + 18)), (64, 0, 64))
        draw = ImageDraw.Draw(sheet)
        for i, w in enumerate(part):
            x, y = i % COLS * (w0 + 6), i // COLS * (h0 + 18)
            draw.text((x + 2, y + 2), w[0], fill=(255, 255, 0))
            shot = Image.open(RUNS / "shots" / f"{w[0]}.png").convert("RGB").crop(CROP)
            sheet.paste(shot.resize((w0, h0), Image.NEAREST), (x, y + 16))
        sheet.save(SHEETS / f"{stem}_s{n // (COLS * ROWS) + 1:02d}.png")


def sheets(names, wins, rows):
    """The sheets of these banks (all without names), and index.tsv with the ids and the text of every tile."""
    by_bank = defaultdict(list)
    for w in wins:
        if not names or w[1].split("_")[0] in names:
            by_bank[w[1]].append(w)
    with ProcessPoolExecutor(JOBS) as pool:
        list(pool.map(bank_sheets, by_bank.values()))
    index = ["window\tids\tenglish"] + [f"{w[0]}\t{' '.join(w[3])}\t{' / '.join(rows[k]['en'] for k in w[3])}" for w in wins]
    (SHEETS / "index.tsv").write_text("\n".join(index) + "\n", encoding="utf-8", newline="\n")


def main(names):
    wins, rows = windows()
    at = addresses()
    engine = sha1(b"".join(p.read_bytes() for p in [insert.OUT / "program.bin", *LUA])).hexdigest()
    for d in (RUNS / "shots", SHEETS):
        d.mkdir(parents=True, exist_ok=True)
    (ROOT / "build/strings.tsv").write_text("".join(f"{k}\t{code(k)}\n" for k in rows), encoding="utf-8", newline="\n")
    size = -(-len(wins) // JOBS)
    # A colour set by a string stays for the strings after it: the test menus that set one are drawn last.
    colours = {bank(k) for k, r in rows.items() if re.search(r"\{(hash|[RGB][0-9A-F]{2}\})", r["en"])}
    drawn = sorted(wins, key=lambda w: w[1] in colours)
    jobs = {f"j{n}": drawn[n * size:(n + 1) * size] for n in range(JOBS)}

    def listing(job):
        return "".join(
            "\t".join([w[0], "-" if w[1] == "exe" else f"work/en/{w[1]}.bin", f"{w[2]:08X}",
                       ",".join(at[k] for k in w[3]), ",".join(code(k) for k in w[3])]) + "\n" for w in jobs[job])

    def key(job):
        text = "".join(insert.shown(rows[k]) + "\0" for w in jobs[job] for k in w[3])
        return sha1((engine + listing(job) + text).encode()).hexdigest()

    def run(job):
        out = RUNS / job
        out.mkdir(exist_ok=True)
        (out / "list.tsv").write_text(listing(job), encoding="utf-8", newline="\n")
        args = [sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", str(ROM), "--out", str(out), "--debugger",
                "--frames", "90000", "--var", "SCENE='3000'", "--var", "MASHN=60",
                "--var", f"LIST='{(out / 'list.tsv').relative_to(ROOT).as_posix()}'"]
        for p in LUA:
            args += ["--script", str(p)]
        status = run_cmd(args, RUNS / f"{job}.log", 900)
        log = (out / "log.txt").read_text(encoding="utf-8", errors="replace")
        shown = set(re.findall(r"^TEXT (\w+)$", log, re.M))
        missing = [k for w in jobs[job] for k in w[3] if code(k) not in shown]
        if status or missing or not re.search(r"^DONE ", log, re.M):
            print(job, "exit", status, len(missing), "strings not drawn", missing[:5])
            return status or 1
        for w in jobs[job]:
            shutil.move(out / f"{w[0]}.png", RUNS / "shots" / f"{w[0]}.png")
        return 0

    done = run_pool(list(jobs), run, workers=JOBS, key=key, marker=lambda j: RUNS / f"{j}.done")
    print(len(wins), "windows,", len(rows), "strings:", done)
    if any(v.startswith("FAIL") for v in done.values()):
        return 1
    sheets(names, wins, rows)
    print(len(list(SHEETS.glob("*_s*.png"))), "sheets")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
