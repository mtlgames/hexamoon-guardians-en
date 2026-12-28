"""The gate both the pre-commit check (tools/check.py) and phase 7 (tools/phase7_check.py) run on the English build.

    python -X utf8 tools/gate.py

- the banks in work/en are built again when any input changed (insert.inputs);
- script: `batches.py lint` (every Japanese line has English and passes the checks) and the box export through
  tools/boxes.py and docs/boxes.tsv;
- program and text overlays: every pointer is followed in the finished bank and the string there, expanded with the
  dictionary of the finished program, is the intended English; the write log (original and final bytes) passes
  tools/romdiff.py; hook sites held the expected instructions and nothing branches into them; nothing still reads a
  vacated address;
- archive: every redrawn picture the specs call for is at every place its original was, whole records, streams inside
  records and the credit cards' index; the font is the patched one; everything else is the original; the subtitles;
- leftover Japanese in the program and the decoded overlays, outside the verified English, is listed run by run in
  tools/leftover_known.tsv.
"""
import hashlib
import json
import re
import struct
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

import boxes
import dictionary
import extract
import gfx
import gfx_credits
import gfx_nested
import hexa_archive as archive
import ike
import insert
import jp_left
import latin
import marker
import movies
import romdiff
import subtitles

ROOT = extract.ROOT
EN = ROOT / "work/en"
BASE = extract.EXE                  # address of the program file's byte 0
KNOWN = ROOT / "tools/leftover_known.tsv"
ENDS, WORDS, SCRATCH = 0x80011D80, 0x80011F80, 0x80012580
TABLE = (0x80011AC0, 0x8001277C)    # the retired glyph codes: widths, code, dictionary, parse scratch
WIDTHS = 0x80011B00
# address: the instructions of the original that tools/latin.asm and tools/subtitles.asm replace
HOOKS = {0x80048498: "521f010c", 0x80048108: "3e70010c", 0x80048164: "0800828c00000000",
         0x8002D2D0: "2158a00021480000", 0x8002D7C4: "e0afe4940400a214", 0x8002D4DC: "f4ff4224",
         0x8002ED28: "0000a28000000000", 0x8002E19C: "d0ffbd272000b4af", 0x8002E630: "000083900012020025104300",
         0x8002E884: "020044a000004292", 0x8002E8A4: "01005226"}


def intended(r):
    """The bytes the player must get for a row, before packing."""
    return insert.TITLE.encode("cp932") if r["box"] == "card-title" else insert.encode(insert.shown(r))


def built_entries(program):
    """The dictionary as the finished program holds it."""
    ends = struct.unpack_from("<256H", program, ENDS - BASE)
    words = program[WORDS - BASE:WORDS - BASE + dictionary.DATA_BYTES]
    return [words[ends[n - 1]:ends[n]] for n in range(1, dictionary.COUNT + 1)]


def follow(data, site):
    """The address a pointer site of a bank gives: a literal word, or a lui and its addiu/ori."""
    if "+" not in site:
        return struct.unpack_from("<I", data, int(site, 16))[0]
    hi, lo = (int(x, 16) for x in site.split("+"))
    low = struct.unpack_from("<H", data, lo)[0]
    if data[lo + 3] >> 2 == 9 and low >= 0x8000:
        low -= 0x10000
    return ((struct.unpack_from("<H", data, hi)[0] << 16) + low) & 0xFFFFFFFF


def merged(spans):
    out = []
    for a, b in sorted(spans):
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def text_bank(name, old, new, base, rows, targets, entries, jp_bytes):
    """(problems, writes, moved rows as (id, start, end of the Japanese)) of one bank. jp_bytes(row): the Japanese
    as the original must hold it. A write is (offset, original bytes, final bytes, name), as tools/romdiff.py takes."""
    bad, spans, pointers, moved = [], [], {}, []
    slots = {r["id"]: insert.slot(r, targets) for r in rows}
    regions = merged(slots.values())
    for r in rows:
        p, key = marker.offset(r), r["id"]
        japanese = jp_bytes(r)
        if old[p:p + len(japanese) + 1] != japanese + b"\0":
            bad.append(f"{key}: the original does not hold its Japanese at {p:#x}")
        at = {p} if r["fixed"] or not r["ptr"] else set()  # the code reads these where they are
        for site in r["ptr"]:
            if follow(old, site) != base + p:
                bad.append(f"{key}: the original pointer at {site} does not give the string")
            to = follow(new, site) - base
            at.add(to)
            if "+" in site:
                where, value = int(site.split("+")[1], 16), struct.pack("<H", (base + to) & 0xFFFF)
            else:
                where, value = int(site, 16), struct.pack("<I", (base + to) & 0xFFFFFFFF)
            write = (where, old[where:where + len(value)], value, f"{key} pointer {site}")
            if pointers.setdefault((where, value), write) is not write:
                continue  # several luis share one addiu
        if len(at) != 1:
            bad.append(f"{key}: its readers disagree where it is: {sorted(map(hex, at))}")
        for t in at:
            if not any(a <= t < b for a, b in regions):
                bad.append(f"{key}: points at {base + t:08X}, outside the text slots")
                continue
            end = new.find(0, t)
            try:
                got = new[t:end] if r["box"] == "card-title" else dictionary.expand(new[t:end], entries)
            except IndexError:
                got = None
            if got != intended(r):
                bad.append(f"{key}: the string at {base + t:08X} is not its English")
            spans.append((t, end + 1, key))
        if p not in at:
            moved.append((key, p, p + len(japanese) + 1))
    spans.sort()
    for (a, b, one), (c, d, other) in zip(spans, spans[1:]):
        if c < b:
            bad.append(f"{one} and {other}: their strings overlap at {base + c:08X}")
    writes = list(pointers.values())
    for a, b in regions:  # a slot holds the English that was followed into it, and NULs
        final = bytearray(b - a)
        for c, d, _ in spans:
            if a <= c and d <= b:
                final[c - a:d - a] = new[c:d]
        writes.append((a, old[a:b], bytes(final), f"{name} text at {a:#x}"))
    return bad, writes, moved


def assembled(old, new, sector):
    """The program as tools/latin.asm and tools/subtitles.asm change the original, with the built dictionary."""
    with tempfile.TemporaryDirectory() as tmp:
        ends = new[ENDS - BASE:ENDS - BASE + 512]
        words = new[WORDS - BASE:WORDS - BASE + dictionary.DATA_BYTES]
        patched = marker.program(old, Path(tmp), ends=ends, words=words)
        return insert.movie_subtitles(patched, sector, Path(tmp))


def code_writes(old, asm):
    """(problems, writes) of the assembled changes: only in the retired table and at the pinned hook sites."""
    bad, writes = [], []
    sites = {address - BASE: bytes.fromhex(words) for address, words in HOOKS.items()}
    for at, words in sites.items():
        if old[at:at + len(words)] != words:
            bad.append(f"SLPS: {at + BASE:08X} does not hold the instructions the hook replaces")
        if asm[at:at + len(words)] == words:
            bad.append(f"SLPS: the hook at {at + BASE:08X} is not assembled")
    if asm[WIDTHS - BASE:WIDTHS - BASE + len(latin.widths())] != latin.widths():
        bad.append("SLPS: the width table is not the font's")
    allowed = [(TABLE[0] - BASE, SCRATCH - BASE)] + [(at, at + len(w)) for at, w in sites.items()]
    for a, b in merged((i, i + 1) for i, (x, y) in enumerate(zip(old, asm)) if x != y):
        if not any(c <= a and b <= d for c, d in allowed):
            bad.append(f"SLPS: the assembly writes at {a + BASE:08X}, which is no hook")
        writes.append((a, old[a:b], asm[a:b], "asm"))
    return bad, writes


def code_end(record, data):
    return min([len(data)] + [a[0] for a in extract.POOLS.get(record, []) + extract.FIXED.get(record, [])])


def interiors(banks):
    """Branches, jumps and address words of the original that land inside a replaced span, past its first byte."""
    spans = [(a, a + len(bytes.fromhex(w))) for a, w in HOOKS.items()]
    bad = []
    for record, base, data in banks:
        start, end = (0x4600, 0x5B194) if record == "exe" else (extract.code_start(data), code_end(record, data))
        found = []
        for p in range(start, end - 3, 4):
            w = struct.unpack_from("<I", data, p)[0]
            op, rs = w >> 26, (w >> 21) & 31
            if op in (2, 3):
                found.append((p, 0x80000000 | (w & 0x3FFFFFF) << 2))
            elif op in (1, 4, 5, 6, 7) or op in (16, 17, 18) and rs == 8:  # the R3000 has no likely branches
                found.append((p, base + p + 4 + struct.unpack_from("<h", data, p)[0] * 4))
        found += [(p, struct.unpack_from("<I", data, p)[0]) for p in range(0, len(data) - 3, 4)
                  if not start <= p < end]
        for p, to in found:
            for a, b in spans:
                if a < to < b and not a <= base + p < b:
                    bad.append(f"{record}: {base + p:08X} goes to {to:08X}, inside the hook at {a:08X}")
    return bad


def vacated(banks, moved, verified):
    """References in the finished banks to an address a relocated string left, other than the verified pointers.
    banks: [(record, base, data)]; moved: {record: [(id, start, end)]}; verified: {record: set of sites}."""
    bad = []
    old_exe = {BASE + p: key for key, a, b in moved.get("exe", []) for p in range(a, b)}
    for record, base, data in banks:
        start, end = (0x4600, 0x5B194) if record == "exe" else (extract.code_start(data), code_end(record, data))
        own = {base + p: key for key, a, b in moved.get(record, []) for p in range(a, b)}
        for address, keys in ((base, own), (BASE, old_exe if record != "exe" else {})):
            if not keys:
                continue
            for off, sites in extract.references(data, address, start, end).items():
                key = keys.get(address + off)
                for site in sites if key else []:
                    if site not in verified.get(record, set()):
                        bad.append(f"{record}: {site} still reads {address + off:08X}, where {key} was")
    return bad


def whole(name, old, new, wanted):
    """A record that is one picture: it is the redraw, in the original's form."""
    if not ike.is_compressed(old):
        return [] if new == wanted else [f"{name}: not the redraw"]
    return [] if unpacks_to(new, 0, wanted) == len(new) else [f"{name}: does not unpack to the redraw"]


def stream_length(data, at):
    return 13 + (data[at + 5] << 16 | data[at + 6] | data[at + 7] << 8)


def unpacks_to(data, at, wanted):
    """The packed length of the stream at `at` if it unpacks to wanted, else None."""
    try:
        n = stream_length(data, at)
        return n if ike.decompress(data[at:at + n]) == wanted else None
    except (ValueError, IndexError):
        return None


def pictures_inside(name, old, new, sites, wanted):
    """A record with pictures inside. sites: every (offset, length) of a stream in the original; wanted: {offset:
    redraw}. Where the record is an index of (number, offset) pairs (the credits), each entry is followed."""
    if len(old) != len(new):
        return [f"{name}: {len(new)} bytes, {len(old)} originally"]
    indexed = all(struct.unpack_from("<II", old, 8 * k) == (k, at) for k, (at, _) in enumerate(sites, 1))
    bad = []
    if not indexed:
        rest = bytearray(new)
        for at, length in sites:
            if at not in wanted:
                continue
            n = unpacks_to(new, at, wanted[at])
            if n is None or n > length or any(new[at + n:at + length]):
                bad.append(f"{name}: the picture at {at:#x} is not the redraw")
            rest[at:at + length] = old[at:at + length]
        if rest != old:
            bad.append(f"{name}: bytes outside the redrawn pictures changed")
        return bad
    head = bytearray(new[:sites[0][0]])
    for k in range(1, len(sites) + 1):
        head[8 * k + 4:8 * k + 8] = old[8 * k + 4:8 * k + 8]
    if head != old[:sites[0][0]]:
        bad.append(f"{name}: the index changed beyond its offsets")
    end = sites[0][0]
    for k, (at, length) in enumerate(sites, 1):
        off = struct.unpack_from("<I", new, 8 * k + 4)[0]
        if off % 4 or off < end or any(new[end:off]):
            bad.append(f"{name}: index entry {k} points at {off:#x}, not after the picture before it")
        if at in wanted:
            n = unpacks_to(new, off, wanted[at])
        else:
            n = length if new[off:off + length] == old[at:at + length] else None
        if n is None:
            bad.append(f"{name}: index entry {k} does not reach its picture")
            n = length
        end = off + n
    if any(new[end:]):
        bad.append(f"{name}: bytes after the last picture")
    return bad


def redraws():
    """(problems, {name: bytes}) of build/gfx against what the specs and generators say is drawn."""
    names = {"0088_9800", "1417_9999", "n0030", "n0031", "n0032"} | {f"n{n}" for n in gfx_credits.cards()}
    for path in (ROOT / "gfx").glob("*.json"):
        names |= {s["file"] for s in json.loads(path.read_text(encoding="utf-8"))["images"] if "keep" not in s}
    want = {copy for name in names for copy in gfx.copies(name)}
    have = {p.stem: p.read_bytes() for p in insert.GFX.glob("*.bin")}
    bad = [f"picture {n}: the specs draw it, build/gfx lacks it" for n in sorted(want - set(have))]
    bad += [f"picture {n}: in build/gfx, but no spec draws it" for n in sorted(set(have) - want)]
    bad += [f"picture {n}: the redraw is the original" for n in sorted(want & set(have)) if have[n] == gfx.source(n)]
    return bad, {n: have[n] for n in want & set(have)}


def split(built):
    """(archive, what follows its last record)."""
    count = struct.unpack_from("<I", built, 24)[0]
    _, start, size = struct.unpack_from("<III", built, 28 + (count - 1) * 12)
    end = (start + -(-size // archive.SECTOR)) * archive.SECTOR
    return built[:end], built[end:]


def padded(data, record):
    _, start, size = record
    return data[start * archive.SECTOR:(start + -(-size // archive.SECTOR)) * archive.SECTOR]


def the_archive(old, new, tail, overlays, pictures, font):
    """Problems of the built archive's records. overlays: the record indices tools/gate.py checks as text."""
    before, after = archive.records(old), archive.records(new)
    if [r[0] for r in before] != [r[0] for r in after]:
        return ["HEXAMOON.BIN: the records changed ids"]
    index_end = 28 + len(before) * 12
    bad = []
    if old[:28] != new[:28] or old[index_end:before[0][1] * archive.SECTOR] != new[index_end:after[0][1] * archive.SECTOR]:
        bad.append("HEXAMOON.BIN: the index header changed")
    nested = {p["sha"]: p["sites"] for p in gfx_nested.index()}
    wholes, inside = {}, defaultdict(dict)
    for name, data in pictures.items():
        sites = nested.get(hashlib.sha1(gfx.source(name)).hexdigest(), [])
        for record, at, _ in sites:
            inside[record][at] = data
        if not name.startswith("n"):
            wholes[int(name.split("_")[0])] = data
        elif not sites:
            bad.append(f"picture {name}: no record holds it")
    every = defaultdict(set)
    for sites in nested.values():
        for record, at, length in sites:
            every[record].add((at, length))
    bad += [f"record {i}: a whole picture that also holds pictures, which nothing checks"
            for i in sorted(set(wholes) & set(inside))]
    for i, (a, b) in enumerate(zip(before, after)):
        x, y = archive.raw(old, a), archive.raw(new, b)
        if i == insert.FONT:
            if y != font:
                bad.append("record 89: not the patched font")
        elif i in wholes:
            bad += whole(f"record {i}", x, y, wholes[i])
        elif i in inside:
            bad += pictures_inside(f"record {i}", x, y, sorted(every[i]), inside[i])
        elif i not in overlays and x != y:
            bad.append(f"record {i}: changed, and nothing should write it")
        if padded(new, b) != (padded(old, a) if x == y else y.ljust(len(padded(new, b)), b"\0")):
            bad.append(f"record {i}: its sector padding changed")
    want = subtitles.blob((EN / "module.bin").read_bytes())
    if tail != want:
        bad.append("HEXAMOON.BIN: what follows the last record is not the subtitle blob")
    listed = {}
    for r in movies.table(movies.CUES):
        listed[subtitles.number(r["movie"])] = listed.get(subtitles.number(r["movie"]), 0) + 1
    at, blocks = subtitles.DIRECTORY, {}
    while (entry := struct.unpack_from("<HHI", tail, at))[0] != 0xFFFF:
        blocks[entry[0]] = struct.unpack_from("<I", tail, entry[2] * archive.SECTOR)[0]
        at += 8
    if blocks != listed:
        bad.append("HEXAMOON.BIN: the subtitle blob does not hold every line of script/movies.tsv")
    return bad


def leftovers(masked):
    """masked: [(bank name, original, built)] with the verified English blanked. Runs of Japanese left unchanged,
    each to be listed in KNOWN as `bank, hex offset, hex bytes, reason`."""
    known = {}
    for line in KNOWN.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            bank, offset, raw, reason = line.split("\t")
            known[bank, int(offset, 16), raw] = reason.strip()
    bad, seen = [f"{KNOWN.name}: {k[0]} {k[1]:#x}: no reason" for k, v in known.items() if not v], set()
    for bank, old, new in masked:
        for s, e in jp_left.scan(new, jp_left.sjis_char, 0, len(new), 4):
            text = new[s:e].decode("cp932", "replace")
            if old[s:e] != new[s:e] or not jp_left.text_like(text):
                continue
            key = bank, s, new[s:e].hex()
            seen.add(key)
            if key not in known:
                bad.append(f"Japanese left: {bank}\t{s:X}\t{key[2]}\t{text}")
    bad += [f"{KNOWN.name}: {k[0]} {k[1]:#x} is no longer found" for k in known if k not in seen]
    return bad, len(seen)


def blank(data, ranges):
    out = bytearray(data)
    for a, b in ranges:
        out[a:b] = bytes(b - a)
    return bytes(out)


def banks():
    """(problems, summary lines) of the built program, overlays and archive."""
    old_exe = (archive.BIN.parent / "SLPS_026.41").read_bytes()
    exe = (EN / "SLPS_026.41").read_bytes()
    arc = archive.BIN.read_bytes()
    built, tail = split((EN / "HEXAMOON.BIN").read_bytes())
    before, after = archive.records(arc), archive.records(built)
    if len(exe) != len(old_exe) or len(before) != len(after):
        return ["the program or the archive changed size"], []
    table, entries = extract.codec(old_exe), built_entries(exe)

    def japanese(r):
        return table.encode(r["jp"])

    scripts = {("exe" if path.stem == "exe" else int(path.stem.split("_")[0])): rows for path, rows in insert.script()}
    originals = [("exe", BASE, old_exe)]
    finished = [("exe", BASE, exe)]
    for i in extract.OVERLAYS:
        base = extract.OLD if i == 1493 else extract.OVERLAY
        originals.append((i, base, archive.unpacked(arc, before[i])))
        finished.append((i, base, archive.unpacked(built, after[i])))
    bad, moved, verified, masked, log, strings = [], {}, {}, [], [], 0
    bad_code, code = code_writes(old_exe, assembled(old_exe, exe, len(built) // archive.SECTOR))
    bad += bad_code + interiors(originals)
    for (record, base, old), (_, _, new) in zip(originals, finished):
        rows = scripts.get(record, [])
        found, writes, moved[record] = text_bank(str(record), old, new, base, rows,
                                                 extract.sites(record, old), entries, japanese)
        bad += found
        strings += len(rows)
        verified[record] = {site for r in rows for site in r["ptr"]}
        text = [(w[0], w[0] + len(w[1])) for w in writes if " text at " in w[3]]
        if record == "exe":
            writes += code
            text.append((TABLE[0] - BASE, SCRATCH - BASE))
        for at, was, now in insert.plate_writes(record, base):
            writes.append((at, was, now, f"name plate call {base + at:08X}"))
            if new[at:at + 4] != now:
                bad.append(f"{record}: the name plate call at {base + at:08X} is not the corrected one")
        if rows or old != new:
            bad += [f"{record}: {e[:200]}" for e in romdiff.check(old, new, [], writes)[0][:10]]
        log += [f"{record}\t{at:X}\t{a.hex()}\t{b.hex()}\t{by}" for at, a, b, by in sorted(writes)]
        masked.append((str(record), blank(old, text), blank(new, text)))
    (EN / "writes.tsv").write_text("\n".join(log) + "\n", encoding="utf-8", newline="\n")
    bad += vacated(finished, moved, verified)
    lines = [f"text: {strings} strings followed from their pointers, "
             f"{sum(map(len, moved.values()))} relocated, {len(log)} writes logged"]
    bad_pictures, pictures = redraws()
    codes = struct.unpack_from("<1757H", old_exe, 0x800119C0 - BASE)
    font = latin.move_symbols(latin.patch_font(archive.raw(arc, before[insert.FONT])), codes)
    overlays = {i for i in scripts if i != "exe"}
    bad += bad_pictures + the_archive(arc, built, tail, overlays, pictures, font)
    lines.append(f"archive: {len(pictures)} pictures and the font compared")
    left, listed = leftovers(masked)
    bad += left
    lines.append(f"leftover Japanese: {listed} runs, all listed in {KNOWN.name}")
    return bad, lines


def plain(text):
    """Script text as tools/boxes.py reads it: commands removed, line breaks written \\n."""
    return re.sub(r"\{\w+\}", "", text.replace("{br}", "\\n").replace("{space}", " "))


def hidden():
    """Rows marked data hold no text to insert: commands only, or overlay 2004, which is never loaded."""
    return [f"{r['id']}: marked data, but holds text"
            for path in sorted(extract.SCRIPT.glob("*.json")) if not path.stem.startswith("1493_")
            for r in json.loads(path.read_text(encoding="utf-8"))
            if r["status"] == "data" and re.sub(r"\{\w+\}", "", r["jp"]).strip()]


def box_export(root=ROOT):
    """Problems of tools/boxes.py on every line. root: where the shot paths of docs/boxes.tsv start. A missing shot
    fails: the shots are in work/, so a clone makes them again (tools/marker_check.py) before this passes."""
    rows = [[r["id"], marker.group(r), plain(r["jp"]), plain(insert.shown(r))]
            for _, script in insert.script() for r in script]
    return boxes.problems(rows, boxes.read_tsv(ROOT / "docs/boxes.tsv", 5), root)


def fresh():
    """Build work/en again unless it was built from the inputs as they are."""
    sys.path.append(str(ROOT))
    import build
    for disc in build.DISCS[:1]:
        build.unpack(disc)
    outputs = [EN / n for n in ("SLPS_026.41", "HEXAMOON.BIN", "module.bin", "inputs.sha1")]
    if not all(p.exists() for p in outputs) or outputs[-1].read_text() != insert.inputs():
        insert.prepare()


def main():
    lint = subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "lint"], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", errors="replace")
    bad = [f"batches.py lint failed:\n{(lint.stdout + lint.stderr)[-2000:]}"] if lint.returncode else []
    bad += hidden()
    print(f"{'FAIL' if bad else 'ok  '} strict script lint", flush=True)
    if not any((ROOT / "rom").glob("*.bin")):
        print("no dumps in rom/: bank checks skipped")
    else:
        fresh()
        found = box_export()
        print(f"{'FAIL' if found else 'ok  '} boxes")
        bad += found
        found, lines = banks()
        print("\n".join(f"{'FAIL' if found else 'ok  '} {line}" for line in lines))
        bad += found
    print("\n".join(bad[:300]))
    print("gate: " + (f"{len(bad)} problems" if bad else "ok"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
