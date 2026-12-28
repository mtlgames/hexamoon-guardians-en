"""Phase 1 check: the facts in docs/re/ hold against the dumped disc.

    python -X utf8 tools/recon_check.py

Needs the unpacked tree (build.py makes it). Exits non-zero at the first claim that fails.
"""
import hashlib
import re
import struct
import sys
from pathlib import Path

import gfx_survey
import hexa_archive
import ike

ROOT = Path(__file__).resolve().parent.parent
BASE = 0x800DE480
EXE_BASE = 0x80010000 - 0x800
FONT_TABLE = 0x800119C0


def check(condition, claim):
    if not condition:
        sys.exit(f"recon check failed: {claim}")
    print("ok:", claim)


def referenced(data):
    """Addresses built by lui + addiu pairs."""
    high, out = {}, set()
    for (word,) in struct.iter_unpack("<I", data[:len(data) // 4 * 4]):
        op, rs, rt, imm = word >> 26, (word >> 21) & 31, (word >> 16) & 31, word & 0xFFFF
        if op == 0x0F:
            high[rt] = imm
        elif op == 0x09 and rs in high:
            out.add(((high[rs] << 16) + (imm - 0x10000 if imm & 0x8000 else imm)) & 0xFFFFFFFF)
    return out


def main():
    for name in ("archive.md", "text.md", "graphics.md"):
        text = (ROOT / "docs" / "re" / name).read_text(encoding="utf-8")
        check("PENDING" not in text, f"docs/re/{name} is written")

    data = hexa_archive.BIN.read_bytes()
    records = hexa_archive.records(data)
    check(len(records) == 3585, "the index's 3585 records tile HEXAMOON.BIN exactly")

    unpacked = []
    wrong_size = 0
    for record in records:
        blob = hexa_archive.raw(data, record)
        out = hexa_archive.unpacked(data, record)
        if ike.is_compressed(blob):
            wrong_size += struct.unpack_from("<H", blob, 0x0B)[0] != len(out) & 0xFFFF
        unpacked.append(out)
    check(not wrong_size, "every ike stream unpacks to the size in its header")

    # script 1010: every Japanese string before the code is reached from the code at the overlay base
    script = next(unpacked[i] for i in range(1471, 1567) if records[i][0] == 1010)
    refs = referenced(script)
    starts = [m.start() for m in re.finditer(rb"(?<=\x00)[\x81-\x9f\xe0-\xea][^\x00]*\x00", script[:0x1480])
              if m.start() % 4 == 0]
    reached = sum(BASE + s in refs for s in starts)
    check(len(starts) > 150 and reached >= len(starts) - 2,
          f"script 1010: {reached} of {len(starts)} strings referenced by lui/addiu at {BASE:#x}")

    exe = (ROOT / "work" / "disc1" / "tree" / "SLPS_026.41").read_bytes()
    table = []
    offset = FONT_TABLE - EXE_BASE
    while exe[offset:offset + 2] != b"\xff\xff" and len(table) < 2000:
        table.append(struct.unpack_from("<H", exe, offset)[0])
        offset += 2
    check(len(table) == 1757 and table == sorted(table), "the font table: 1757 sorted Shift-JIS codes at 0x800119C0")

    images = set()
    for blob in unpacked:
        for _, image, _ in gfx_survey.tims(blob):
            images.add(hashlib.sha1(image.tobytes() + repr(image.size).encode()).hexdigest())
    check(len(images) == 1307, "the graphics survey covers all 1307 distinct TIMs")


if __name__ == "__main__":
    main()
