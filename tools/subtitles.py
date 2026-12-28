"""English movie subtitles: script/movies.tsv drawn into bitmaps that tools/subtitles.asm paints over the movies.

The blob goes after the last record of the built HEXAMOON.BIN: one sector of code (module.bin, its directory at the
end), then one block per movie with speech: u32 count, `count` entries of {u16 first frame, u16 end frame, x, y, width,
height, u32 offset in the block}, and the 2-bit bitmaps (0 clear, 1 outline, 2 letter; four pixels a byte, low first).

    python -X utf8 tools/subtitles.py OUTDIR     every cue as a PNG sheet, to read before a build
"""
import struct
import sys
from pathlib import Path

import latin
import movies

SECTOR = 2048
FPS = 15                  # 10 sectors a frame at double speed, every movie
WIDTH, BOTTOM, PITCH = 296, 228, 12
BLOCK_SECTORS = 9         # 80123800..80128000: the gap between the player's two frame buffers
DIRECTORY = 0x600         # offset of the directory in the module's sector (tools/subtitles.asm)


def number(movie):
    return int(movie[-5:])


def wrap(text):
    """At most two lines of WIDTH pixels, the break that leaves them most even."""
    if latin.width(text) <= WIDTH:
        return [text]
    words = text.split()
    fits = [(a, b) for a, b in ((" ".join(words[:i]), " ".join(words[i:])) for i in range(1, len(words)))
            if latin.width(a) <= WIDTH and latin.width(b) <= WIDTH]
    if not fits:
        raise ValueError(f"subtitle does not fit two lines: {text!r}")
    return list(min(fits, key=lambda p: max(map(latin.width, p))))


def draw(text):
    """(width, height, rows of 0/1/2): centred lines, white letters with a one pixel outline all round."""
    lines = wrap(text)
    sizes = [latin.width(t) - 1 for t in lines]
    width = (max(sizes) + 2 + 3) // 4 * 4
    height = PITCH * len(lines) - 1
    ink = set()
    for n, (line, size) in enumerate(zip(lines, sizes)):
        x = (width - size) // 2
        for c in line:
            for dx, column in enumerate(latin.GLYPHS[c]):
                ink |= {(x + dx, n * PITCH + 1 + row) for row in range(9) if column >> row & 1}
            x += latin.ADVANCE[c]
    around = {(x + i, y + j) for x, y in ink for i in (-1, 0, 1) for j in (-1, 0, 1)}
    return width, height, [[2 if (x, y) in ink else 1 if (x, y) in around else 0 for x in range(width)]
                           for y in range(height)]


def cues():
    """{movie number: [(first frame, end frame, width, height, rows)]}, later starts first: the module takes the
    first cue that holds the frame."""
    out = {}
    for r in movies.table(movies.CUES):
        first, end = int(float(r["start"]) * FPS) + 1, int(float(r["end"]) * FPS) + 1
        out.setdefault(number(r["movie"]), []).append((first, end, *draw(r["en"])))
    return {n: sorted(v, key=lambda c: -c[0]) for n, v in out.items()}


def block(entries):
    head, body = struct.pack("<I", len(entries)), bytearray()
    start = 4 + 16 * len(entries)
    for first, end, width, height, rows in entries:
        x, y = (320 - width) // 2, BOTTOM - height
        head += struct.pack("<6HI", first, end, x, y, width, height, start + len(body))
        for row in rows:
            body += bytes(sum(v << 2 * i for i, v in enumerate(row[p:p + 4])) for p in range(0, width, 4))
    out = head + body
    if len(out) > BLOCK_SECTORS * SECTOR:
        raise ValueError(f"a movie's subtitles take {len(out)} bytes, {BLOCK_SECTORS * SECTOR} are free")
    return out + bytes(-len(out) % SECTOR)


def blob(module):
    """The bytes to append to the archive: the module with its directory, then each movie's block."""
    assert len(module) <= DIRECTORY
    directory, blocks, at = bytearray(), bytearray(), 1
    for movie, entries in sorted(cues().items()):
        data = block(entries)
        directory += struct.pack("<HHI", movie, len(data) // SECTOR, at)
        at += len(data) // SECTOR
        blocks += data
    sector = module.ljust(DIRECTORY, b"\0") + directory + struct.pack("<HHI", 0xFFFF, 0, 0)
    assert len(sector) <= SECTOR
    return sector.ljust(SECTOR, b"\0") + bytes(blocks)


def main(out):
    from PIL import Image
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    drawn = [c for _, v in sorted(cues().items()) for c in v[::-1]]
    for page in range(0, len(drawn), 20):
        sheet = Image.new("RGB", (320, 20 * 26), (90, 110, 140))
        for i, (_, _, width, height, rows) in enumerate(drawn[page:page + 20]):
            for y, row in enumerate(rows):
                for x, v in enumerate(row):
                    if v:
                        sheet.putpixel(((320 - width) // 2 + x, i * 26 + y), (240,) * 3 if v == 2 else (0,) * 3)
        sheet.resize((960, 20 * 26 * 3), 0).save(out / f"subs{page // 20}.png")


if __name__ == "__main__":
    main(sys.argv[1])
