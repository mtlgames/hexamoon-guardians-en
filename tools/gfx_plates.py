"""English name plates: image 88, 52 cells of 64x16 (docs/re/speakers.md), from gfx/plates.txt (one name per line).

    python -X utf8 tools/gfx_plates.py      build/gfx/0088_9800.bin and work/gfx/plates_en.png (the game's palette 2)

The bar behind the names is rebuilt from the pixels that carry no lettering in any of the 52 cells. Ink is colour 15,
its outline colour 2, as in the original. Letters are the dialogue font's (tools/latin.py) with a narrower M.
"""
from collections import Counter

import numpy as np
from PIL import Image

import extract
import latin
import tim

ROOT = extract.ROOT
FILE, TOP, INK, EDGE = "0088_9800", 48, 15, 2
PIXELS = 8 + 524 + 12  # header, 16x16 palette block, image block header
WIDEST = 62
GLYPHS = {**latin.GLYPHS, "M": (0x7F, 0x02, 0x0C, 0x02, 0x7F), " ": (0, 0)}


def bar(cells):
    out = np.zeros((16, 64), np.uint8)
    for y in range(16):
        for x in range(64):
            plain = Counter(int(v) for v in cells[:, y, x] if v not in (INK, EDGE))
            out[y, x] = plain.most_common(1)[0][0] if plain else out[y, x - 1]
    return out


def columns(name):
    out = []
    for c in name:
        out += [*GLYPHS[c], 0]
    return out[:-1]


def main():
    data = bytearray((ROOT / "work/unpacked" / f"{FILE}.bin").read_bytes())
    packed = np.frombuffer(bytes(data[PIXELS:PIXELS + 128 * 256]), np.uint8).reshape(256, 128)
    px = np.empty((256, 256), np.uint8)
    px[:, 0::2], px[:, 1::2] = packed & 15, packed >> 4
    names = (ROOT / "gfx/plates.txt").read_text(encoding="utf-8").splitlines()
    if len(names) != 52:
        raise SystemExit(f"{len(names)} names, 52 wanted")
    spots = [(TOP + 16 * (n // 4), 64 * (n % 4)) for n in range(52)]
    plate = bar(np.stack([px[y:y + 16, x:x + 64] for y, x in spots]))
    for name, (y, x) in zip(names, spots):
        cols = columns(name)
        if len(cols) > WIDEST:
            raise SystemExit(f"{name}: {len(cols)}px, over {WIDEST}")
        ink = [(4 + row, (64 - len(cols)) // 2 + n) for n, bits in enumerate(cols) for row in range(9) if bits >> row & 1]
        cell = plate.copy()
        for a, b in ink:
            cell[a - 1:a + 2, b - 1:b + 2] = EDGE
        for a, b in ink:
            cell[a, b] = INK
        px[y:y + 16, x:x + 64] = cell
    data[PIXELS:PIXELS + 128 * 256] = (px[:, 0::2] | px[:, 1::2] << 4).tobytes()
    (ROOT / "build/gfx").mkdir(parents=True, exist_ok=True)
    (ROOT / f"build/gfx/{FILE}.bin").write_bytes(data)
    shot = tim.read_tim(bytes(data), 0, 2)[0]
    shot.resize((1024, 1024), Image.NEAREST).save(ROOT / "work/gfx/plates_en.png")
    print("52 name plates")


def file_label():
    """Image 1253, a 48x24 tag "Fileから" beside a red cross: "From" over "File" in the same ink."""
    data = bytearray((ROOT / "work/unpacked/1417_9999.bin").read_bytes())
    for y in range(24):
        data[PIXELS + y * 128:PIXELS + y * 128 + 16] = b"\x11" * 16  # 32 pixels of the tag's own colour
    for text, top in (("From", 3), ("File", 13)):
        for x, bits in enumerate(columns(text), 3):
            for row in range(9):
                if bits >> row & 1:
                    at, shift = PIXELS + (top + row) * 128 + x // 2, x % 2 * 4
                    data[at] = data[at] & ~(15 << shift) | INK << shift
    (ROOT / "build/gfx/1417_9999.bin").write_bytes(data)
    tim.read_tim(bytes(data))[0].crop((0, 0, 64, 24)).resize((512, 192), Image.NEAREST).save(ROOT / "work/gfx/en/1253.png")
    print("1 label")


if __name__ == "__main__":
    main()
    file_label()
