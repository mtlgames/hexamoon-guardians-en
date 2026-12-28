"""The phase 7 gate: the English build holds every text, picture and subtitle, and writes nowhere else.

    python -X utf8 tools/phase7_check.py

- build.py, then tools/check.py (dump hashes, tests, script lint: widths, control codes) and tools/phase6_check.py
  (lines reviewed, surveyed pictures drawn, subtitle table);
- docs/polish.md has no open item; no redraw changes pixels outside its lettering (tools/gfx_outside.py);
- both built discs, unpacked again: only the program and HEXAMOON.BIN differ from the originals, and they are the
  files of work/en;
- the program differs only in text slots, their pointers and the listed code patches;
- the archive differs only in text overlays (their slots and pointers), the font, redrawn pictures and, after the last
  record, the subtitles; every copy of a redrawn picture inside another record holds the redraw;
- the movie subtitles of script/movies.tsv are in the blob, and the three hooks of the movie player are in.
"""
import hashlib
import struct
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import extract
import gfx
import gfx_outside
import hexa_archive as archive
import ike
import insert
import movies
import subtitles

ROOT = extract.ROOT
EN = ROOT / "work/en"
BASE = extract.EXE                  # address of the program file's byte 0
# (address, instructions) of tools/latin.asm and tools/subtitles.asm, and the retired glyph table they live in
CODE = [(0x80048498, 1), (0x80048108, 1), (0x80048164, 2), (0x8002D2D0, 2), (0x8002D7C4, 2), (0x8002D4DC, 1),
        (0x8002ED28, 2), (0x8002E19C, 2), (0x8002E630, 3), (0x8002E884, 2), (0x8002E8A4, 1)]
TABLE = (0x80011AC0, 0x8001277C)


def step(*args):
    r = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    said = (r.stdout + r.stderr).strip()
    return [f"{args[0]} failed:\n{said[-2000:]}"] if r.returncode else [], f"{args[0]}: {said.splitlines()[-1][:150]}"


def changed(old, new):
    return {i for i, (a, b) in enumerate(zip(old, new)) if a != b}


def text_ranges(rows, targets, shift=0):
    """The offsets a text bank may change: each row's slot and its pointers."""
    out = set()
    for r in rows:
        out |= {p + shift for p in range(*insert.slot(r, targets))}
        for site in r["ptr"]:
            if "+" in site:
                lo = int(site.split("+")[1], 16)
                out |= {lo + shift, lo + 1 + shift}
            else:
                out |= {int(site, 16) + shift + n for n in range(4)}
    return out


def stray(name, old, new, allowed):
    if len(old) != len(new):
        return [f"{name}: {len(new)} bytes, {len(old)} originally"]
    out = sorted(changed(old, new) - allowed)
    return [f"{name}: {len(out)} bytes written outside the allowed ranges, first at {out[0]:#x}"] if out else []


def split(built):
    """(archive, what follows its last record)."""
    count = struct.unpack_from("<I", built, 24)[0]
    _, start, size = struct.unpack_from("<III", built, 28 + (count - 1) * 12)
    end = (start + -(-size // archive.SECTOR)) * archive.SECTOR
    return built[:end], built[end:]


def program(rows):
    old = (archive.BIN.parent / "SLPS_026.41").read_bytes()
    new = (EN / "SLPS_026.41").read_bytes()
    allowed = text_ranges(rows, extract.sites("exe", old))
    for address, words in CODE:
        allowed |= set(range(address - BASE, address - BASE + 4 * words))
    allowed |= set(range(TABLE[0] - BASE, TABLE[1] - BASE))
    bad = stray("SLPS", old, new, allowed)
    hooks = {0x80048498: (3, 0x80011B80), 0x80048108: (3, None), 0x80048164: (2, None)}
    for address, (op, to) in hooks.items():
        word = struct.unpack_from("<I", new, address - BASE)[0]
        target = 0x80000000 | (word & 0x3FFFFFF) << 2
        if word >> 26 != op or (target != to if to else not 0x80123000 <= target < 0x80123600):
            bad.append(f"SLPS: the movie hook at {address:08X} is missing")
    return bad, f"program: {len(changed(old, new))} bytes changed, all allowed"


def pictures_inside(data, i, built):
    """The streams of record i of the original that were redrawn, as (offset, packed length, new bytes)."""
    redrawn = {hashlib.sha1(gfx.source(p.stem)).hexdigest(): p.read_bytes() for p in insert.GFX.glob("*.bin")}
    old = archive.raw(data, archive.records(data)[i])
    found = []
    at = old.find(ike.MAGIC, 1)
    while at >= 0:
        try:
            sha = hashlib.sha1(ike.decompress(old[at:])).hexdigest()
        except (ValueError, IndexError):
            sha = None
        if sha in redrawn:
            found.append((at, 13 + (old[at + 5] << 16 | old[at + 6] | old[at + 7] << 8), redrawn[sha]))
        at = old.find(ike.MAGIC, at + 1)
    return found


def streams(record):
    at = record.find(ike.MAGIC, 1)
    while at >= 0:
        try:
            yield ike.decompress(record[at:])
        except (ValueError, IndexError):
            pass
        at = record.find(ike.MAGIC, at + 1)


def the_archive(scripts):
    old = archive.BIN.read_bytes()
    new, tail = split((EN / "HEXAMOON.BIN").read_bytes())
    before, after = archive.records(old), archive.records(new)
    bad = []
    if [r[0] for r in before] != [r[0] for r in after]:
        return ["HEXAMOON.BIN: the records changed ids"], "archive"
    overlays = {int(path.stem.split("_")[0]): rows for path, rows in scripts if path.stem != "exe"}
    whole = {int(p.stem.split("_")[0]) for p in insert.GFX.glob("[0-9]*.bin")}
    nested = {p["sha"]: p["sites"] for p in insert.gfx_nested.index()}
    holding = {}
    for path in insert.GFX.glob("*.bin"):
        original = gfx.source(path.stem)
        sites = nested.get(hashlib.sha1(original).hexdigest(), [])
        if path.stem.startswith("n") and not sites:
            bad.append(f"picture {path.stem}: no record holds it")
        for record, _, _ in sites:
            holding.setdefault(record, []).append(path)
    differing = 0
    for i, (a, b) in enumerate(zip(before, after)):
        x, y = archive.raw(old, a), archive.raw(new, b)
        if x == y:
            if i in holding:
                bad.append(f"record {i}: holds redrawn pictures but is unchanged")
            continue
        differing += 1
        if i in overlays:
            bad += stray(f"record {i}", x, y, text_ranges(overlays[i], extract.sites(i, x)))
        elif i not in whole and i not in holding and i != insert.FONT:
            bad.append(f"record {i}: changed, and nothing should write it")
    for i, paths in sorted(holding.items()):
        have = {hashlib.sha1(s).hexdigest() for s in streams(archive.raw(new, after[i]))}
        for path in paths:
            if hashlib.sha1(path.read_bytes()).hexdigest() not in have:
                bad.append(f"record {i}: no copy of the redraw of {path.stem}")
            if hashlib.sha1(gfx.source(path.stem)).hexdigest() in have:
                bad.append(f"record {i}: a Japanese copy of {path.stem} is left")
    want = subtitles.blob((EN / "module.bin").read_bytes())
    if tail != want:
        bad.append("HEXAMOON.BIN: what follows the last record is not the subtitle blob")
    listed = {}
    for r in movies.table(movies.CUES):
        listed[subtitles.number(r["movie"])] = listed.get(subtitles.number(r["movie"]), 0) + 1
    at, inside = subtitles.DIRECTORY, {}
    while (entry := struct.unpack_from("<HHI", tail, at))[0] != 0xFFFF:
        inside[entry[0]] = struct.unpack_from("<I", tail, entry[2] * archive.SECTOR)[0]
        at += 8
    if inside != listed:
        bad.append("HEXAMOON.BIN: the subtitle blob does not hold every line of script/movies.tsv")
    return bad, (f"archive: {differing} records changed, {len(holding)} with pictures inside, "
                 f"{sum(inside.values())} subtitles of {len(inside)} movies")


def sha1(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha1").hexdigest()


def disc(number):
    """The built disc unpacked again against the original tree."""
    sys.path.insert(0, str(ROOT))
    import build
    with tempfile.TemporaryDirectory(dir=ROOT / "work") as tmp:
        cue = ROOT / f"build/hexamoon_en_disc{number}.cue"
        subprocess.run([build.tool("dumpsxiso"), "-x", "tree", "-s", "layout.xml", str(cue)], cwd=tmp, check=True,
                       capture_output=True)
        old, new = ROOT / f"work/disc{number}/tree", Path(tmp) / "tree"
        files = {p.relative_to(old).as_posix() for p in old.rglob("*") if p.is_file()}
        got = {p.relative_to(new).as_posix() for p in new.rglob("*") if p.is_file()}
        bad = [f"disc {number}: files differ in number: {sorted(files ^ got)[:5]}"] if files != got else []
        ours = {f"SLPS_026.4{number}": EN / f"SLPS_026.4{number}", "HEXAMOON.BIN": EN / "HEXAMOON.BIN"}
        for name in sorted(files & got):
            want = sha1(ours.get(name, old / name))
            if sha1(new / name) != want:
                bad.append(f"disc {number}: {name} is not the file that was meant to be there")
        return bad, f"disc {number}: {len(files)} files, only {', '.join(sorted(ours))} replaced"


def main():
    bad = []

    def tell(found, line):
        print(f"{'FAIL' if found else 'ok  '} {line}", flush=True)
        bad.extend(found)
    found, line = step("build.py")
    tell(found, line)
    if found:
        print("\n".join(bad))
        return 1
    for tool in ("tools/check.py", "tools/phase6_check.py"):  # phase6 redraws build/gfx: before the files are read
        tell(*step(tool))
    open_items = [l for l in (ROOT / "docs/polish.md").read_text(encoding="utf-8").splitlines() if l.startswith("- [ ]")]
    tell(open_items, f"docs/polish.md: {len(open_items)} open")
    outside = [f"row {s['row']}: pixels changed outside the lettering" for s, _, _ in gfx_outside.check()]
    tell(outside, f"pictures: {len(outside)} change outside their lettering")
    scripts = list(insert.script())
    tell(*program(next(rows for path, rows in scripts if path.stem == "exe")))
    tell(*the_archive(scripts))
    with ThreadPoolExecutor(2) as pool:
        for result in pool.map(disc, (1, 2)):
            tell(*result)
    print("\n".join(bad))
    print("phase 7: " + (f"{len(bad)} problems" if bad else "ok"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
