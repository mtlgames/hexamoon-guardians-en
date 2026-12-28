"""The English program and archive in work/en, without editing either unpacked tree (docs/re/insert.md).

    python -X utf8 tools/insert.py        draw the pictures, then write work/en/ (build.py does this)

Text goes into the pools the Japanese came from, relocated as in the marker build and packed with the dictionary of
tools/dictionary.py. Pictures of build/gfx replace their archive records, recompressed where the record was.
"""
import hashlib
import json
import re
import struct
import subprocess
import sys

import dictionary
import extract
import gfx
import gfx_nested
import hexa_archive as archive
import ike
import latin
import marker
import subtitles

ROOT = extract.ROOT
OUT = ROOT / "work/en"
GFX = ROOT / "build/gfx"
FONT = 89
RAW = {"br": "@", "space": " ", "reset": "*", "continue": ";", "hash00": "#00", "hash10": "#10"}
TITLE = "ＨＥＸＡＭＯＯＮ"      # the memory card manager's title: 28 bytes of Shift-JIS, D18
ON_BOX, OFF_BOX = (108, 134), (144, 182)      # px from the start of an options row: the highlights of ON and OFF
SCRATCH_BYTES = 0x800_1277C - 0x800_12580
# Name plate calls the original has wrong, {record: [(address, wrong name function, the speaker's)]}: the voice and the
# words are Mutsumi's under Daichi's plate (1506_3010_000D8), and Diana's under Muse's (1513_3071_00758).
PLATES = {1506: [(0x800E0BF4, 0x80048F50, 0x80048F84)], 1513: [(0x800DFFAC, 0x80049054, 0x80049088)]}


def plate_writes(record, base):
    """[(offset, original bytes, new bytes)] of the corrected name plate calls of a bank."""
    return [(at - base, *(struct.pack("<I", 3 << 26 | (f & 0xFFFFFFF) >> 2) for f in calls))
            for at, *calls in PLATES.get(record, [])]


def encode(en):
    """Script text to the game's bytes: commands as they were, characters as single glyph bytes."""
    out = bytearray()
    for token, plain in re.findall(r"\{(\w+)\}|([^{]+)", en):
        out += RAW.get(token, token).encode("ascii") if token else latin.encode(plain)
    return bytes(out)


def pad(px):
    """Blank of px, or 1 px less (both widths are even): spaces of 4 px, each with or without the engine's 6 px
    modifier."""
    px -= px % 2
    for spaces in range(px // 4 + 1):
        wide, rest = divmod(px - 4 * spaces, 6)
        if not rest and wide <= spaces:
            return " {space}" * wide + " " * (spaces - wide)
    raise ValueError(f"no blank of {px}px")


def options(en):
    """Centre ON and OFF of an options row in their highlights, and the slash between those."""
    row = re.fullmatch(r"(.*?) +ON ?/ ?OFF", en)[1]
    at = latin.width(row)
    for word, start, end in (("ON", *ON_BOX), ("/", ON_BOX[1], OFF_BOX[0]), ("OFF", *OFF_BOX)):
        gap = (start + end - latin.width(word) - 1) // 2 - at  # the ink sits 1 to 2 px right of this on screen
        row += pad(gap) + word
        at += gap - gap % 2 + latin.width(word)
    return row


def shown(r):
    if r["box"] == "options" and r["en"].endswith("OFF"):
        return options(r["en"])
    return r["en"]


def script():
    """[(file, rows to write)] of the script files."""
    for path in sorted(extract.SCRIPT.glob("*.json")):
        yield path, [r for r in json.loads(path.read_text(encoding="utf8")) if r["status"] != "data"]


def texts():
    """({id: packed bytes}, dictionary entries)."""
    plain = {}
    for _, rows in script():
        for r in rows:
            if not r["en"] and r["jp"].strip("　 "):
                raise ValueError(f"{r['id']}: no English")
            plain[r["id"]] = TITLE.encode("cp932") if r["box"] == "card-title" else encode(shown(r))
    skip = {r["id"] for _, rows in script() for r in rows if r["box"] == "card-title"}
    entries = dictionary.pick([s for i, s in sorted(plain.items()) if i not in skip])
    packed = {}
    for i, s in plain.items():
        packed[i] = s if i in skip else dictionary.pack(s, entries)
        if i not in skip:
            assert dictionary.expand(packed[i], entries) == s and len(s) < SCRATCH_BYTES, i
    return packed, entries


def slot(r, targets):
    """(start, end) of the bytes a string owns: its field and NUL, and the alignment padding after them unless code
    points into it."""
    p = marker.offset(r)
    end = p + r["max"] + 1
    if not r["fixed"] and not p % 4:
        while end % 4 and end not in targets:
            end += 1
    return p, end


def allocate(free, movers, base, length):
    """{id: offset} for the movers in the free byte ranges, each in the signed 64 KiB its pointers can reach, or
    None. Longest first into the tightest range that holds it."""
    ranges = []  # [start, end], merged, cut where the upper half of the address changes
    for p in sorted(free):
        if ranges and ranges[-1][1] == p and marker.high(base + p, 9) == marker.high(base + ranges[-1][0], 9):
            ranges[-1][1] += 1
        else:
            ranges.append([p, p + 1])
    out = {}
    for r, s in sorted(movers, key=lambda pair: (-len(pair[1]), pair[0]["id"])):
        hi = marker.high(base + marker.offset(r), 9)
        fits = [x for x in ranges if x[1] - x[0] > len(s) and marker.high(base + x[0], 9) == hi]
        if not fits:
            return None
        best = min(fits, key=lambda x: (x[1] - x[0], x[0]))
        out[r["id"]] = best[0]
        best[0] += len(s) + 1
    return out


def place(raw, base, entries, targets):
    """The bank with every string of entries = [(row, bytes)] written, relocated where it no longer fits. Strings that
    fit stay put; if that leaves the holes too small, the whole movable pool is packed again. Sets row["at"]."""
    data = bytearray(raw)
    stay, movers, free = [], [], set()
    for r, s in entries:
        p, end = slot(r, targets)
        data[p:end] = bytes(end - p)
        if len(s) < r["max"] + 1:
            stay.append((r, s))
            if not r["fixed"]:
                free.update(range(p + len(s) + 1, end))
        elif r["fixed"]:
            raise ValueError(r["id"] + " exceeds its fixed field")
        else:
            movers.append((r, s))
            free.update(range(p, end))
    found = allocate(free, movers, base, len(data))
    if found is None:
        for r, s in stay:
            if not r["fixed"]:
                free.update(range(*slot(r, targets)))
                data[slice(*slot(r, targets))] = bytes(len(range(*slot(r, targets))))
        movers += [x for x in stay if not x[0]["fixed"]]
        stay = [x for x in stay if x[0]["fixed"]]
        found = allocate(free, movers, base, len(data))
    if found is None:
        need = sum(len(s) + 1 for _, s in movers)
        raise ValueError(f"{entries[0][0]['id']}: the pool is too small: {need} bytes into {len(free)}")
    for r, s in stay:
        r["at"] = marker.offset(r)
    for r, s in movers:
        r["at"] = found[r["id"]]
        if r["at"] != marker.offset(r):
            marker.relocate(data, base, r, r["at"])
    for r, s in entries:
        data[r["at"]:r["at"] + len(s)] = s
    for r, s in entries:
        assert data[r["at"]:r["at"] + len(s) + 1] == s + b"\0", r["id"]
    assert len(data) == len(raw)
    return data


def rebuild(data, changed):
    """The archive with the records of changed = {index: bytes} replaced; later records move when one grows."""
    index = archive.records(data)
    head = index[0][1] * archive.SECTOR
    out = bytearray(data[:head])
    for i, record in enumerate(index):
        blob = changed.get(i)
        size = record[2] if blob is None else len(blob)
        struct.pack_into("<III", out, 28 + i * 12, record[0], len(out) // archive.SECTOR, size)
        if blob is None:
            start = record[1] * archive.SECTOR
            out += data[start:start + -(-size // archive.SECTOR) * archive.SECTOR]
        else:
            out += blob.ljust(-(-size // archive.SECTOR) * archive.SECTOR, b"\0")
    assert [r[0] for r in archive.records(out)] == [r[0] for r in index]
    return bytes(out)


def pictures(data):
    """{index: record bytes} of the redrawn pictures, whole records and the streams inside others."""
    index, out = archive.records(data), {}
    nested = {p["sha"]: p["sites"] for p in gfx_nested.index()}
    inside = []  # (site, new bytes)
    for path in sorted(GFX.glob("*.bin")):
        new, original = path.read_bytes(), gfx.source(path.stem)
        sites = nested.get(hashlib.sha1(original).hexdigest(), [])
        inside += [(site, new) for site in sites]
        if path.stem.startswith("n"):
            assert sites, path.name
            continue
        i, file_id = map(int, path.stem.split("_"))
        record = index[i]
        assert record[0] == file_id, path.name
        old = archive.raw(data, record)
        if ike.is_compressed(old):
            assert len(ike.decompress(old)) == len(new), path.name
            packed = ike.compress(new, old)
            assert ike.decompress(packed) == new, path.name
            out[i] = packed
        else:
            assert len(old) == len(new), path.name
            out[i] = new
    for i in sorted({site[0] for site, _ in inside}):
        original = archive.raw(data, index[i])
        streams = {}  # offset: (length there, our packed stream)
        for (record, at, length), new in inside:
            if record == i:
                old = original[at:at + length]
                assert len(ike.decompress(old)) == len(new)
                streams[at] = length, ike.compress(new, old, room=length)
        record = bytearray(out.get(i, original))
        if all(len(packed) <= length for length, packed in streams.values()):
            for at, (length, packed) in streams.items():
                record[at:at + length] = packed.ljust(length, b"\0")
        else:
            every = sorted({(at, length) for p in nested.values() for r, at, length in p if r == i})
            record = repack(record, [(at, length, streams.get(at, (0, None))[1]) for at, length in every])
        out[i] = bytes(record)
    return out


def repack(record, streams):
    """A record that is an index of (number, offset) pairs and then its pictures, 4-byte aligned (the credits,
    record 3579), with [(offset, length, new packed stream or None)] laid out again. The record keeps its length."""
    for k, (at, _, _) in enumerate(streams, 1):
        if struct.unpack_from("<II", record, 8 * k) != (k, at):
            raise ValueError(f"a picture at {at:X} does not fit where it is, and the record has no index of it")
    out = bytearray(record[:streams[0][0]])
    for k, (at, length, packed) in enumerate(streams, 1):
        out += bytes(-len(out) % 4)
        struct.pack_into("<I", out, 8 * k + 4, len(out))
        out += record[at:at + length] if packed is None else packed
    if len(out) > len(record):
        raise ValueError(f"the pictures of the record need {len(out)} bytes, {len(record)} there")
    return out.ljust(len(record), b"\0")


def draw():
    """Redraw every picture from its spec."""
    if GFX.exists():
        for path in GFX.glob("*.bin"):
            path.unlink()
    for tool in ("gfx.py", "gfx_plates.py", "gfx_battle.py", "gfx_credits.py"):
        subprocess.run([sys.executable, "-X", "utf8", ROOT / "tools" / tool], cwd=ROOT, check=True)


def movie_subtitles(program, sector, folder=OUT):
    """The program with the subtitle hooks, and folder/module.bin, for a blob at `sector` of the archive."""
    (folder / "program.bin").write_bytes(program)
    subprocess.run([ROOT / "tools/armips/armips.exe", ROOT / "tools/subtitles.asm", "-erroronwarning",
                    "-equ", "SUBSEC", str(sector)], cwd=folder, check=True)
    return (folder / "program.bin").read_bytes()


def inputs():
    """A hash of everything work/en and build/gfx are made from, beside the dumps (rom.sha1)."""
    paths = [ROOT / "rom.sha1", *(ROOT / "tools").glob("*.py"), *(ROOT / "tools").glob("*.asm")]
    for folder in ("script", "gfx", "fonts"):
        paths += [p for p in (ROOT / folder).rglob("*") if p.is_file()]
    digest = hashlib.sha1()
    for path in sorted(paths):
        digest.update(path.relative_to(ROOT).as_posix().encode() + b"\0" + hashlib.sha1(path.read_bytes()).digest())
    return digest.hexdigest()


def prepare():
    OUT.mkdir(parents=True, exist_ok=True)
    stamp, made_from = OUT / "inputs.sha1", inputs()
    stamp.unlink(missing_ok=True)
    draw()
    exe = (archive.BIN.parent / "SLPS_026.41").read_bytes()
    arc = archive.BIN.read_bytes()
    index = archive.records(arc)
    packed, entries = texts()
    addresses = ["#id\taddress\tbytes"]
    changed, moved, patched = pictures(arc), 0, None
    for path, rows in script():
        main = path.stem == "exe"
        if not main:
            i, file_id = map(int, path.stem.split("_"))
            assert index[i][0] == file_id
        raw = exe if main else archive.raw(arc, index[i])
        base = extract.EXE if main else extract.OVERLAY
        record = "exe" if main else i
        data = place(raw, base, [(r, packed[r["id"]]) for r in rows], extract.sites(record, raw))
        for at, old, new in plate_writes(record, base):
            assert data[at:at + 4] == old, f"{record}: no such name plate call at {base + at:08X}"
            data[at:at + 4] = new
        for r in rows:
            moved += r["at"] != marker.offset(r)
            addresses.append(f"{r['id']}\t{base + r['at']:08X}\t{len(packed[r['id']])}")
        if main:
            ends, words = dictionary.blobs(entries)
            patched = marker.program(data, OUT, ends=ends, words=words)
        else:
            changed[i] = bytes(data)
            (OUT / (path.stem + ".bin")).write_bytes(data)
    table = [int.from_bytes(c.encode("cp932"), "big") for c in latin.SYMBOLS]
    codes = struct.unpack_from("<1757H", exe, 0x800119C0 - extract.EXE)
    assert all(c in codes for c in table)
    changed[FONT] = latin.move_symbols(latin.patch_font(archive.raw(arc, index[FONT])), codes)
    built = rebuild(arc, changed)
    patched = movie_subtitles(patched, len(built) // archive.SECTOR)
    (OUT / "HEXAMOON.BIN").write_bytes(built + subtitles.blob((OUT / "module.bin").read_bytes()))
    for disc in (1, 2):
        (OUT / f"SLPS_026.4{disc}").write_bytes(patched)
    (OUT / "addresses.tsv").write_text("\n".join(addresses) + "\n", encoding="utf8", newline="\n")
    stamp.write_text(made_from)
    used = sum(map(len, packed.values()))
    print(f"{len(packed)} strings, {used} bytes packed, {len(entries)} dictionary entries, {moved} relocated, "
          f"{len(changed)} records replaced")


if __name__ == "__main__":
    prepare()
