"""Extract the shared EXE and section 1 overlays. See docs/re/extraction.md."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import struct

import hexa_archive
from tbl import Table

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "script"
EXE = 0x80010000 - 0x800  # include the PS-X EXE header in file offsets
OVERLAY = 0x800DE480
OLD = 0x800BBE48  # record 1493, linked against an earlier executable
OVERLAYS = range(1471, 1567)

# Half-open pools in file coordinates, including alignment up to the next word.
POOLS = {
    "exe": [
        (0x984, 0xC84), (0xCC8, 0xCFC), (0xD1C, 0xD78), (0xD88, 0xDA8),
        (0xDB8, 0xDD8), (0xDE8, 0x1564), (0x16C8, 0x17C4), (0x187C, 0x18AC),
        (0x1BE0, 0x1C24), (0x1F88, 0x1FB0), (0x2064, 0x21C0), (0x2F7C, 0x2FDC),
        (0x3118, 0x31BC), (0x31CC, 0x321C), (0x3288, 0x3934), (0x3E50, 0x3F54),
        (0x3F74, 0x4068), (0x41DC, 0x445C), (0x44D4, 0x45F8),
        (0x63B44, 0x63B50), (0x63B70, 0x63BAC), (0x63BB0, 0x63C1C),
        (0x63CAC, 0x63CBC), (0x63CC0, 0x63CD0), (0x63CEC, 0x63CF0), (0x63CF8, 0x63DD4),
    ],
    1480: [(0x4498, 0x46F8)],
    1492: [(0x231C, 0x23FC), (0x2464, 0x255C), (0x25AC, 0x2B10)],
    1494: [(0xCB98, 0xCC68)],
}
# start, end, record size, offset of the NUL-padded label within each record
FIXED = {
    1491: [(0x1F04, 0x397C, 44, 9)],
    1555: [(0x2D00, 0x3138, 12, 4), (0x3168, 0x98E0, 44, 8)],
}


def codec(exe):
    """Use the game's glyph repertoire, including the private icon codes."""
    start = 0x800119C0 - EXE
    codes = struct.unpack_from("<1758H", exe, start)
    if codes[-1] != 0xFFFF or len(set(codes)) != 1758:
        raise ValueError("unexpected font table")
    lines = [f"{n:04X}={n.to_bytes(2, 'big').decode('cp932')}" for n in codes[:-1]]
    lines.append("9871=碗")  # only in the abandoned 2004 script
    # Complete commands are single tokens. Preserve case and leading zeroes.
    commands = {"@": "br", " ": "space", "*": "reset", ";": "continue",
                "#00": "hash00", "#10": "hash10"}
    for opcode, values in {
        "N": [f"{i:02}" for i in range(52)] + ["99"],
        "T": "012", "H": ["0", "1", "2", "3", "4", "5", "100", "200", "202"],
        "C": ["0", "201"], **dict.fromkeys("RGB", ["00", "40", "80", "A0", "B0", "ff"]),
    }.items():
        for value in values:
            commands[opcode + value] = opcode + value
    lines.extend(f"{raw.encode().hex()}={{{token}}}" for raw, token in commands.items())
    return Table(lines)


def word(data, pos):
    return struct.unpack_from("<I", data, pos)[0]


def code_start(data):
    """First function prologue (addiu sp,sp,-frame)."""
    return next(p for p in range(4, len(data), 4) if word(data, p) & 0xFFFF8000 == 0x27BD8000)


def fields(record, data):
    """Yield (start, terminator, fixed slot bytes or 0). Never trim blanks."""
    pools = list(POOLS.get(record, []))
    if record != "exe":
        code = code_start(data)
        pools.insert(0, (4, code))
    for pos, end in pools:
        while pos < end:
            w = word(data, pos)
            if not w or (record == 1480 and 0x534 <= pos < 0x540):
                pos += 4
                continue
            if record != "exe" and OVERLAY + code <= w < OVERLAY + len(data):
                pos += 4  # switch table
                continue
            stop = data.index(0, pos, end)
            if stop == pos:
                raise ValueError(f"{record} unexpected data at {pos:#x}")
            yield pos, stop, 0
            pos = (stop + 4) & ~3
    for start, end, stride, offset in FIXED.get(record, []):
        for p in range(start, end, stride):
            pos = p + offset
            stop = data.index(0, pos, p + stride)
            if any(data[stop:p + stride]):
                raise ValueError(f"{record} nonzero label padding at {stop:#x}")
            if stop > pos:
                yield pos, stop, stride - offset


def references(data, base, start, end):
    """Find literal addresses and register pairs. Return offsets in the source file."""
    high = {}
    incoming = defaultdict(lambda: defaultdict(set))
    refs = defaultdict(list)
    target = None
    for p in range(start, end - 3, 4):
        w = word(data, p)
        op, rs, rt = w >> 26, (w >> 21) & 31, (w >> 16) & 31
        # Several branches load the upper half in the delay slot and jump to
        # a common addiu. Keep all these sites, even for long forward jumps.
        if p in incoming:
            high.update(incoming.pop(p))
        if op in (9, 13) and rs in high:
            imm = w & 0xFFFF
            if op == 9 and imm >= 0x8000:
                imm -= 0x10000
            for hi in sorted(high[rs]):
                addr = (word(data, hi) & 0xFFFF) << 16
                refs[addr + imm - base].append(f"{hi:X}+{p:X}")
        if op == 15 and not rs:
            high[rt] = {p}
        elif 8 <= op < 16 or 32 <= op <= 39:
            high.pop(rt, None)
        elif op == 0:
            high.pop((w >> 11) & 31, None)
        if target is not None and p < target < end:
            for reg, sites in high.items():
                incoming[target][reg].update(sites)
        target = None
        if op == 2:
            target = (0x80000000 | ((w & 0x3FFFFFF) << 2)) - base
        elif op in (1, 4, 5, 6, 7):
            target = p + 4 + struct.unpack_from("<h", data, p)[0] * 4
    # Unaligned words in instruction streams straddle two instructions. Only
    # data outside the code region may contain packed, unaligned pointers.
    for m in re.finditer(rb"(?=...\x80)", data, re.S):
        p = m.start()
        if p % 4 and start <= p < end:
            continue
        target = word(data, p) - base
        if 0 <= target < len(data):
            refs[target].append(f"{p:X}")
    return refs


def classify(record, scene, pos, text):
    if record == 1493:
        return "unused", "Obsolete overlay 2004, superseded by 2050."
    if not re.sub(r"\{\w+\}", "", text):
        return "data", "Parser commands only."
    if record == "exe":
        if pos == 0xE8C:
            return "card-title", "BIOS title, copied as 29 bytes including NUL. Keep Shift-JIS."
        if (0x33AC <= pos < 0x38E0 and text.startswith("{N")) or 0x4220 <= pos < 0x43A0 or pos == 0x4578:
            return "battle", ""
        if 0x43F4 <= pos < 0x4440:
            return "options", ""
        if 0xD6C <= pos < 0xE60 and pos != 0xDE8:
            return "disc", ""
        if 0xEC4 <= pos < 0x1564 or 0x63B74 <= pos < 0x63C18:
            return "card", ""
        return "diagnostic", ""
    if scene == 0 or (pos == 4 and text.lower().startswith("ｔａｌｋ")) or (record, pos) == (1500, 0x54C):
        return "diagnostic", "Overlay error label."
    if scene in (3, 5011, 5013, 20000, 30000, 30001, 30100, 30101, 30102) or 6011 <= scene <= 6016:
        return "debug", ""
    if record == 1494 and pos >= 0xCB98:
        return "choice", ""
    if 10000 <= scene < 30000:
        return "battle", ""
    return ("recap" if scene == 80000 else "dialogue"), ""


def sites(record, data):
    if record == "exe":
        return references(data, EXE, 0x4600, 0x5B194)
    end = min([len(data)] + [a[0] for a in POOLS.get(record, []) + FIXED.get(record, [])])
    return references(data, OLD if record == 1493 else OVERLAY, code_start(data), end)


def extract(record, scene, data, table, lang="en"):
    name = "exe" if record == "exe" else f"{record}_{scene}"
    refs = sites(record, data)
    rows = []
    for pos, stop, fixed in fields(record, data):
        key = f"{name}_{pos:05X}"
        raw = data[pos:stop]
        text, used = table.decode(raw, length=len(raw))
        if used != len(raw) or table.encode(text) != raw:
            raise ValueError(f"{key}: roundtrip failed")
        box, note = classify(record, scene, pos, text)
        if "[" in text and record == 1489:
            note = "Font test. Preserve the original single-byte escapes."
        if (record, pos) == (1500, 0x54C):
            note = "Malformed overlay error label. The original contains a single ASCII a."
        if not fixed and pos not in refs:
            note = "No direct pointer found. Keep in place until proven relocatable."
        rows.append(dict(id=key, ptr=refs.get(pos, []), jp=text, **{lang: ""},
                         max=(fixed or stop - pos + 1) - 1, fixed=bool(fixed or box == "card-title" or pos not in refs),
                         box=box, status="data" if box in ("unused", "data") else "todo", notes=note))
    return name, rows


def banks(exe, archive, lang="en"):
    table = codec(exe)
    yield extract("exe", None, exe, table, lang)
    index = hexa_archive.records(archive)
    for i in OVERLAYS:
        rec = index[i]
        yield extract(i, rec[0], hexa_archive.unpacked(archive, rec), table, lang)


def dump(out, sources, force=False):
    out.mkdir(parents=True, exist_ok=True)
    for name, rows in sources:
        path = out / f"{name}.json"
        if not rows or (path.exists() and not force):
            continue
        with path.open("w" if force else "x", encoding="utf-8", newline="\n") as f:
            json.dump(rows, f, ensure_ascii=False, indent=1)
            f.write("\n")
        print(f"{name}: {len(rows)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=SCRIPT)
    parser.add_argument("--lang", default="en")
    parser.add_argument("--force", action="store_true", help="overwrite existing files including translations")
    args = parser.parse_args()
    source = hexa_archive.BIN
    dump(args.out, banks(source.with_name("SLPS_026.41").read_bytes(), source.read_bytes(), args.lang), args.force)
