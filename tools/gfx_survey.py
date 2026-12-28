"""Render every distinct TIM in the unpacked archive into labelled contact sheets (graphics-text survey).

    python -X utf8 tools/hexa_archive.py work/unpacked
    python -X utf8 tools/gfx_survey.py work/unpacked work/qa/gfx/survey

Writes index.tsv (hash, size, VRAM position, every "file@offset" holding it) and sheetNNN.png (label = index).
"""
import hashlib
import sys
from pathlib import Path

from PIL import Image, ImageDraw

import tim

CELL_W, CELL_H, COLS, ROWS = 256, 256, 6, 5


def tims(data):
    """(offset, image, vram) for each TIM in a file."""
    at = data.find(b"\x10\x00\x00\x00")
    while at >= 0:
        try:
            found = tim.read_tim(data, at) if at % 4 == 0 else None
        except Exception:  # a chance "10 00 00 00" in non-image data
            found = None
        if found:
            yield at, found[0], found[2]
            at += found[1] - 1
        at = data.find(b"\x10\x00\x00\x00", at + 1)


def main(source, outdir):
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    seen = {}
    for path in sorted(Path(source).iterdir()):
        for offset, image, vram in tims(path.read_bytes()):
            key = hashlib.sha1(image.tobytes() + repr(image.size).encode()).hexdigest()[:12]
            if key not in seen:
                seen[key] = [image, vram, []]
            seen[key][2].append(f"{path.stem}@{offset:x}")
    with open(out / "index.tsv", "w", encoding="utf-8", newline="\n") as index:
        for number, (key, (image, vram, where)) in enumerate(seen.items()):
            index.write(f"{number}\t{key}\t{image.width}x{image.height}\t{vram[0]},{vram[1]}\t{' '.join(where)}\n")
    images = [entry[0] for entry in seen.values()]
    per = COLS * ROWS
    for page in range(0, len(images), per):
        sheet = Image.new("RGB", (COLS * (CELL_W + 4), ROWS * (CELL_H + 4)), (90, 0, 90))
        draw = ImageDraw.Draw(sheet)
        for slot, image in enumerate(images[page:page + per]):
            x, y = slot % COLS * (CELL_W + 4), slot // COLS * (CELL_H + 4)
            thumb = image.copy()
            thumb.thumbnail((CELL_W, CELL_H))
            sheet.paste(thumb, (x, y))
            draw.rectangle((x, y, x + 34, y + 10), fill=(0, 0, 0))
            draw.text((x + 2, y), str(page + slot), fill=(255, 255, 0))
        sheet.save(out / f"sheet{page // per:03d}.png")
    print(len(images), "distinct images,", (len(images) + per - 1) // per, "sheets")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
