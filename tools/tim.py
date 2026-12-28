"""PS1 TIM images: parse, and render to PNG for the graphics survey.

    python -X utf8 tools/tim.py OUTDIR FILE...     one PNG per TIM found at the start of each FILE (CLUT 0)
"""
import struct
import sys
from pathlib import Path

from PIL import Image


def colour(value):
    r, g, b = (value & 31) << 3, ((value >> 5) & 31) << 3, ((value >> 10) & 31) << 3
    return (r, g, b)


def read_tim(data, offset=0, clut_index=0):
    """(image, bytes used, (vram x, y)) for the TIM at offset, or None if there is none."""
    if data[offset:offset + 4] != b"\x10\x00\x00\x00":
        return None
    flags = struct.unpack_from("<I", data, offset + 4)[0]
    mode, has_clut = flags & 7, flags & 8
    if flags > 15 or mode > 3:
        return None
    pos = offset + 8
    clut = []
    if has_clut:
        length, _, _, width, height = struct.unpack_from("<IHHHH", data, pos)
        row = min(clut_index, height - 1)
        clut = [colour(v) for v in struct.unpack_from(f"<{width}H", data, pos + 12 + row * width * 2)]
        pos += length
    length, x, y, words, height = struct.unpack_from("<IHHHH", data, pos)
    if not words or not height or words > 1024 or height > 512 or length != words * 2 * height + 12:
        return None
    pixels = data[pos + 12:pos + length]
    if len(pixels) < words * 2 * height:
        return None
    if mode == 0:
        width = words * 4
        values = [n for byte in pixels for n in (byte & 15, byte >> 4)]
    elif mode == 1:
        width = words * 2
        values = list(pixels)
    elif mode == 2:
        width = words
        values = [colour(v) for v in struct.unpack(f"<{words * height}H", pixels)]
    else:
        width = words * 2 // 3
        values = [tuple(pixels[r * words * 2 + c * 3:r * words * 2 + c * 3 + 3]) for r in range(height) for c in range(width)]
    if mode < 2:
        if not clut:
            clut = [(n, n, n) for n in range(0, 256, 17 if mode == 0 else 1)]
        values = [clut[v] if v < len(clut) else (255, 0, 255) for v in values]
    image = Image.new("RGB", (width, height))
    image.putdata(values)
    return image, pos + length - offset, (x, y)


def main(outdir, files):
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    for name in files:
        found = read_tim(Path(name).read_bytes())
        if found:
            found[0].save(out / (Path(name).stem + ".png"))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
