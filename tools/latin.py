"""Original 1bpp font. Each hex byte is one column, bit 0 at the top.
Lower-case descenders use an eighth and ninth row (three hex digits).
"""
import struct

# ASCII, in groups of 16. Blank side bearings come from the advance.
ROWS = (
    "00 5f 03.00.03 14.7f.14.7f.14 24.2a.7f.2a.12 23.13.08.64.62 36.49.56.20.50 03",
    "1c.22.41 41.22.1c 14.08.3e.08.14 08.08.3e.08.08 80.60 08.08.08.08 60 60.18.06.01",
    "3e.51.49.45.3e 00.42.7f.40.00 62.51.49.49.46 22.41.49.49.36 18.14.12.7f.10 27.45.45.45.39 3c.4a.49.49.30 01.71.09.05.03",
    "36.49.49.49.36 06.49.49.29.1e 66 80.66 08.14.22.41 14.14.14.14 41.22.14.08 02.01.59.09.06",
    "3e.41.5d.55.5d.11.0e 7e.09.09.09.7e 7f.49.49.49.36 3e.41.41.41.22 7f.41.41.22.1c 7f.49.49.49.41 7f.09.09.09.01 3e.41.49.49.7a",
    "7f.08.08.08.7f 41.7f.41 20.40.40.3f 7f.08.14.22.41 7f.40.40.40 7f.02.0c.10.0c.02.7f 7f.02.04.08.10.7f 3e.41.41.41.3e",
    "7f.09.09.09.06 3e.41.51.21.5e 7f.09.19.29.46 26.49.49.49.32 01.01.7f.01.01 3f.40.40.40.3f 0f.30.40.30.0f 3f.40.30.0c.30.40.3f",
    "63.14.08.14.63 03.04.78.04.03 61.51.49.45.43 7f.41.41 01.06.18.60 41.41.7f 04.02.01.02.04 80.80.80.80.80",
    "01.02 20.54.54.78 7f.44.44.38 38.44.44.44 38.44.44.7f 38.54.54.58 04.7e.05.01 38.144.144.fc",
    "7f.04.04.78 7d 100.fd 7f.10.28.44 3f.40 7c.04.04.78.04.04.78 7c.04.04.78 38.44.44.38",
    "1fc.44.44.38 38.44.44.1fc 7c.08.04.04 48.54.54.24 04.3f.44.40 3c.40.40.7c 1c.20.40.20.1c 3c.40.30.40.3c",
    "44.28.10.28.44 1c.120.120.fc 64.54.54.4c 08.36.41 7f 41.36.08 08.04.08.10.08",
)
GLYPHS = {chr(32+i): tuple(int(x, 16) for x in s.split(".")) for i, s in enumerate(" ".join(ROWS).split())}
ADVANCE = {c: max(3, len(bits)+1) for c, bits in GLYPHS.items()}
ADVANCE[" "] = 4
PHRASE = " The quick brown fox jumps over the lazy dog.  Jiffy quiz! " * 2


SYMBOLS = "♪○×△□"    # the game's own 12 px glyphs, moved to cells 224.. so one byte reaches them
SYMBOL_CELL = 224   # 223 (0xDF) is the dictionary code


def encode(text):
    out = bytearray()
    for c in text:
        if c in GLYPHS:
            out.append(ord(c) + 96)
        elif c in SYMBOLS:
            out.append(SYMBOL_CELL + SYMBOLS.index(c))
        else:
            raise ValueError(f"no Latin glyph for {c!r}")
    return bytes(out)


def width(text):
    return sum(ADVANCE.get(c, 12) if c in SYMBOLS else ADVANCE[c] for c in text)


def widths():
    """The advance of every cell from 128, as tools/latin.asm reads it."""
    return bytes(ADVANCE.values()) + bytes([12] * (SYMBOL_CELL - 128 - len(ADVANCE) + len(SYMBOLS)))


def cell(data, index):
    """(byte offset, bit) of each pixel of a 12x12 cell of the font: 21x21 cells in each of four 1bpp planes."""
    plane, index = divmod(index, 441)
    row, col = divmod(index, 21)
    for y in range(12):
        for x in range(12):
            pixel = (row*12+y)*256 + col*12+x
            yield x, y, 544 + pixel//2, (pixel % 2)*4 + plane


def move_symbols(data, table):
    """Copy the original glyphs of SYMBOLS to their cells. table: the font's Shift-JIS codes in cell order."""
    out = bytearray(data)
    for i, c in enumerate(SYMBOLS):
        source = table.index(int.from_bytes(c.encode("cp932"), "big"))
        for (_, _, a, sa), (_, _, b, sb) in zip(cell(data, source), cell(data, SYMBOL_CELL + i)):
            ink = (data[a] >> sa) & 1
            out[b] = (out[b] & ~(1 << sb)) | (ink << sb)
    return bytes(out)


def patch_font(data):
    """Replace cells 128..222 in plane 0 alone. Keep icons and generated SJIS numbers."""
    assert len(data) == 544 + 128*256 and struct.unpack_from("<HH", data, 540) == (64, 256)
    out = bytearray(data)
    for i, bits in enumerate(GLYPHS.values(), 128):
        row, col = divmod(i, 21)
        for y in range(12):
            for x in range(12):
                pixel = (row*12+y)*256 + col*12+x
                byte, shift = 544 + pixel//2, (pixel%2)*4
                ink = int(2 <= y <= 10 and x < len(bits) and bool(bits[x] & (1 << (y-2))))
                out[byte] = (out[byte] & ~(1 << shift)) | (ink << shift)
    return bytes(out)
