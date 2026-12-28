"""Phase 4. Check committed source text against fresh reads of BOTH original discs."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import sys
import tempfile

import check_rom
import extract
import hexa_archive
from extract import ROOT, SCRIPT, word

sys.path.append(str(ROOT))
import build


def require(condition, why):
    if not condition:
        raise ValueError(why)


def originals():
    check_rom.check()
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        def read(disc):
            build.unpack(disc, Path(tmp))
            tree = Path(tmp) / f"work/disc{disc}/tree"
            return (tree / f"SLPS_026.4{disc}").read_bytes(), (tree / "HEXAMOON.BIN").read_bytes()

        with ThreadPoolExecutor(2) as pool:
            first, second = pool.map(read, build.DISCS)
        require(first == second, "EXE or archive differs between discs")
        return first


# Scan unmasked data, including the middle of structures, before consulting
# the extracted spans. The graphics section contains many kana-shaped pixels.
KANA = rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x7e\x80-\x96]|\x81\x5b)"
RUN = re.compile(KANA + KANA + KANA + b"+")
PAIR = rb"[\x81-\x9f\xe0-\xea\xf0][\x40-\x7e\x80-\xfc]"
TRIPLE = re.compile(rb"(?=" + PAIR * 3 + rb")")
NAMES = ("大地", "ミューズ", "アルテミス", "セレン", "ディアナ", "ルーン", "イシュタル", "カグヤ",
         "ペンテウス", "オルフェウス", "アクタイオン", "ドルガイヤー", "ザグレウス")
NAME = re.compile(b"|".join(re.escape(s.encode("cp932")) for s in NAMES))
ESCAPES = {"1489_3_004D8": ["62"], "1489_3_004FC": ["68", "6E"], "1500_20500_0054C": ["61"]}
UNREFERENCED = {"exe_04524", "1492_30101_023F4"}


def check_rows(record, data, table, expected, rows):
    require(len(expected) == len(rows), f"{record}: wrong row count")
    covered = bytearray(len(data))
    refs = extract.sites(record, data)
    count = Counter()
    for (p, q, width), original, row in zip(extract.fields(record, data), expected, rows, strict=True):
        key = original["id"]
        for field in ("id", "jp", "ptr", "max", "fixed"):
            require(row.get(field) == original[field], f"{key}: changed {field}")
        require(isinstance(row.get("en"), str), f"{key}: missing en")
        if original["status"] == "data":
            require(row.get("status") == "data" and not row["en"], f"{key}: translated data")
        escapes = re.findall(r"\[([0-9A-F]{2})\]", row["jp"])
        require(escapes == ESCAPES.get(key, []), f"{key}: unreviewed escapes {escapes}")
        encoded = table.encode(row["jp"]) + b"\0"
        end = p + width if width else q + 1
        require(encoded.ljust(width, b"\0") == data[p:end], f"{key}: bytes differ")
        require(not any(covered[p:end]), f"{key}: overlapping fields")
        require(not any(k in refs for k in range(p + 1, q)), f"{key}: pointer inside string")
        require(width or row["ptr"] or key in UNREFERENCED, f"{key}: missing pointer")
        covered[p:end] = b"\1" * (end - p)
        count["bytes"] += len(encoded)
        count["labels"] += bool(width)
        count["references"] += len(row["ptr"])
        count["exe" if record == "exe" else "overlays"] += 1
        count["data"] += original["status"] == "data"

    for pattern in (RUN, NAME, TRIPLE):
        for m in pattern.finditer(data):
            start = m.start()
            if record == "exe" and (0x21C0 <= start < 0x2F7C or 0x5C020 <= start < 0x5C170):
                continue  # font map and repeated increasing u16 tables
            if pattern is TRIPLE:
                if covered[start] or not all(data[j:j+2] in table.dec for j in (start, start+2, start+4)):
                    continue
                require(any(covered[start:start+6]), f"{record}: missed glyphs at {start:#x}")
            else:
                require(any(covered[start:m.end()]), f"{record}: missed text at {start:#x}")

    # Catch even one glyph or punctuation alone at a pointer destination.
    # Switch entries in 1484 point to jal instructions. The EXE loads a u16
    # from the end of a numeric table. All three look like single kanji.
    for p in refs:
        if not 0 <= p < len(data) or covered[p] or (record, p) in {
                ("exe", 0x5C0D6), (1484, 0xA0C), (1484, 0xA2C)}:
            continue
        q = data.find(b"\0", p, p + 4096)
        if q <= p or max(data[p:q]) < 128:
            continue
        candidate, _ = table.decode(data[p:q], length=q - p)
        require("[" in candidate, f"{record}: uncovered pointer to {candidate[:25]!r} at {p:#x}")
    return count


def scan_other(record, data):
    require(not NAME.search(data), f"{record}: character name outside text banks")
    matches = [m.start() for m in RUN.finditer(data)]
    if record < 1471:
        # Check the complete TIM extent, including palettes and pixel rows.
        pos = 8
        if word(data, 4) & 8:
            pos += word(data, pos)
        require(word(data, 0) == 16 and pos + word(data, pos) == len(data), f"{record}: non-TIM tail")
    else:
        require(matches == ([0x2FA, 0xC9D6] if record == 2125 else []),
                f"{record}: unexpected kana outside overlays at {matches[:5]}")


def check(exe, archive, directory=SCRIPT):
    index = hexa_archive.records(archive)
    require(len(index) == 3585, "wrong archive index")
    scenes = {word(exe, p) for p in range(0x5B194, 0x5B194 + 95 * 8, 8)}
    require({index[i][0] for i in extract.OVERLAYS} - scenes == {2004}, "scene inventory changed")
    table = extract.codec(exe)
    files = set()
    counts = Counter()
    for i in ["exe", *range(len(index))]:
        if i == "exe":
            data, scene = exe, None
        else:
            data, scene = hexa_archive.unpacked(archive, index[i]), index[i][0]
            if i not in extract.OVERLAYS:
                scan_other(i, data)
                continue
        name, expected = extract.extract(i, scene, data, table)
        rows = []
        if expected:
            path = directory / f"{name}.json"
            files.add(path)
            rows = json.loads(path.read_text(encoding="utf-8"))
        counts.update(check_rows(i, data, table, expected, rows))
    require(files == set(directory.glob("*.json")), "unexpected script bank")
    require(len(files) == 92 and counts == Counter(exe=329, overlays=18017, labels=739,
            bytes=480177, references=19226, data=399), f"coverage changed: {counts}")
    print(f"Both originals agree. {len(index)} records scanned, {len(files)} JSON files.")
    print(f"{counts['exe']} EXE + {counts['overlays']} overlay strings roundtrip, "
          f"{counts['bytes']} bytes including NULs, {counts['labels']} embedded labels, "
          f"{counts['references']} reference sites, {counts['data']} data/unused rows.")


if __name__ == "__main__":
    check(*originals())
