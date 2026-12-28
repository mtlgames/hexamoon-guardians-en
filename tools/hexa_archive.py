"""HEXAMOON.BIN reader (docs/re/archive.md).

The first 25 sectors are the index: 7 u32 of header, then 3585 records (id, first sector, byte size),
stored back to back from sector 25 to the end of the file.

    python -X utf8 tools/hexa_archive.py OUTDIR      unpack every file (decompressed) to OUTDIR/<id>.bin
"""
import struct
import sys
from pathlib import Path

import ike

SECTOR = 2048
BIN = Path(__file__).resolve().parent.parent / "work" / "disc1" / "tree" / "HEXAMOON.BIN"


def records(data):
    """[(file id, first sector, size)] in disc order. Fails if they do not tile the archive exactly."""
    count = struct.unpack_from("<I", data, 6 * 4)[0]
    out = [struct.unpack_from("<III", data, 28 + k * 12) for k in range(count)]
    end = out[0][1]
    for file_id, start, size in out:
        if start != end:
            raise ValueError(f"file {file_id}: starts at sector {start}, expected {end}")
        end = start + (size + SECTOR - 1) // SECTOR
    if end * SECTOR != len(data):
        raise ValueError("records do not reach the end of the archive")
    return out


def raw(data, record):
    _, start, size = record
    return data[start * SECTOR:start * SECTOR + size]


def unpacked(data, record):
    blob = raw(data, record)
    return ike.decompress(blob) if ike.is_compressed(blob) else blob


def main(outdir):
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    data = BIN.read_bytes()
    for index, record in enumerate(records(data)):
        # ids repeat between the archive's sections, so the record index is the unique key
        (out / f"{index:04d}_{record[0]}.bin").write_bytes(unpacked(data, record))


if __name__ == "__main__":
    main(sys.argv[1])
