"""Who says each line and which lines share a window, read from the scripts' code (docs/re/speakers.md).

    python -X utf8 tools/speakers.py      writes docs/re/speakers.tsv from work/unpacked and the EXE

A script opens a window with one of the EXE's name functions (80048EE8.., each draws one {Nxx} plate), appends rows
with 8001A2A0, shows them with 8002EA24 and ends the window with 80048D14. The walk is linear, so the plate that a
branch or a caller left open is not known: such lines get "?".
"""
from collections import defaultdict
import json
from pathlib import Path
import re
import struct

import extract

OUT = extract.ROOT / "docs/re/speakers.tsv"
NAMES = ("Daichi Muse Diana Artemis Lune Selene Kaguya Mutsumi Daiba Ashiura Iwama Yagi Shin Urania Ishtar Jersey "
         "Doctor Principal Kama Girl Woman Man Steel-soldier Kyuzo Imamiya Inukuma Kurume Yagami Kotani Mystery-voice "
         "Janitor Iwata Mafune Serizawa Teacher Head-chef Boy-student Girl-student Everyone Two-people Puppet "
         "Folgore Amergin Mac-Cool Lynceus Bracan Pryderi Caslion Gwydion Va-Hara Tyndareus ???").split()
APPEND, SHOW, END = 0x8001A2A0, 0x8002EA24, 0x80048D14


def plates(exe):
    """{address of a name function: plate number}; 99 is no plate (narration)."""
    out, fn = {}, None
    for a in range(0x80048EE8, 0x80049A20, 4):
        w = extract.word(exe, a - extract.EXE)
        if w == 0x27BDFFE8:
            fn = a
        elif w >> 16 == 0x2484:
            s = 0x80070000 + struct.unpack("<h", struct.pack("<H", w & 0xFFFF))[0] - extract.EXE
            m = re.match(rb"N(\d\d)\0", exe[s:s + 4])
            if m:
                out[fn] = int(m[1])
    return out


def name(n):
    return {99: "-", None: "?"}.get(n) or NAMES[n]


def walk(data, start, rows, names, tag):
    """[(id, speaker, window, row in window)] in code order."""
    at = {int(site.split("+")[1], 16): r for r in rows for site in r["ptr"] if "+" in site}
    plate, window, row, fresh, out = None, 0, 0, True, []
    for p in range(start, len(data) - 3, 4):
        w = extract.word(data, p)
        if w & 0xFFFF8000 == 0x27BD8000:  # a new function
            plate, fresh = None, True
        if w >> 26 == 3:
            target = 0x80000000 | (w & 0x3FFFFFF) << 2
            if target in names:
                plate, fresh = names[target], True
            elif target == END:
                fresh = True
        if p in at:
            r = at[p]
            if m := re.search(r"\{N(\d\d)\}", r["jp"]):
                plate, fresh = int(m[1]), True
            if r["status"] == "data":
                continue
            if fresh:
                window, row, fresh = window + 1, 0, False
            row += 1 + r["jp"].count("{br}")
            out.append((r["id"], name(plate), f"{tag}.{window}", row))
    return out


def table():
    exe = (extract.hexa_archive.BIN.parent / "SLPS_026.41").read_bytes()
    names = plates(exe)
    for path in sorted(extract.SCRIPT.glob("*.json")):
        rows = json.loads(path.read_text(encoding="utf-8"))
        if path.stem == "exe":
            yield from walk(exe, 0x4600, rows, names, "exe")
        else:
            data = (extract.ROOT / f"work/unpacked/{path.stem}.bin").read_bytes()
            yield from walk(data, extract.code_start(data), rows, names, path.stem.split("_")[0])


def main():
    seen = defaultdict(list)
    for key, who, window, row in table():
        seen[key].append((who, f"{window}:{row}"))
    with OUT.open("w", encoding="utf-8", newline="\n") as f:
        f.write("id\tspeakers\twindow:row\n")
        for key, uses in seen.items():  # the n-th speaker says it at the n-th place
            f.write(f"{key}\t{'|'.join(u[0] for u in uses)}\t{' '.join(u[1] for u in uses)}\n")
    print(f"{len(seen)} lines to {OUT.relative_to(extract.ROOT)}")


if __name__ == "__main__":
    main()
