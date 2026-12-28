"""English ending credits: the cards of gfx/credits.txt, inside record 3579 (n8146..n8183).

    python -X utf8 tools/gfx_credits.py [--sheet]    build/gfx/n<card>.bin; --sheet also work/gfx/credits<N>.png

The Japanese is white with a teal glow over dimmed art. The glow, and the white beside it, are painted out from the
art round them, then the English is drawn the same way. Cards not listed (CAST, STAFF, SPECIAL THANKS) are English.
"""
import sys

import cv2
import numpy as np
from PIL import Image

import extract
import gfx
import tim

ROOT = extract.ROOT
STYLES = {"card": [{"fill": [8, 96, 104], "grow": 1.4}, {"fill": [232, 232, 232]}]}
CARDS = range(8146, 8184)
NOTICE_Y = 190  # the copyright line of the last card stays
ERASE = {}      # picture number: boxes where strokes over bright art escape lettering()'s colour test


def cards():
    """{picture number: [TEXT items of tools/gfx.py]}. A line `!x0 y0 x1 y1` adds a box to erase (ERASE)."""
    out, items = {}, None
    ERASE.clear()
    for line in (ROOT / "gfx/credits.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith("@"):
            number = int(line[1:])
            items = out[number] = []
        elif line.startswith("!"):
            ERASE.setdefault(number, []).append([int(v) // 2 for v in line[1:].split("\t")])
        elif line and not line.startswith("#"):
            x, y, anchor, size, text = line.split("\t")
            items.append({"text": text, "style": "card", "font": "ArchivoNarrow.ttf", "weight": 700,
                          "size": int(size) / 2 + 1, "at": [int(x) / 2, int(y) / 2], "anchor": anchor + "m"})
    return out


def lettering(rgb, bottom):
    """The mask of the Japanese: the teal glow and the light pixels within 3 px of it."""
    r, g, b = (rgb[:, :, c].astype(int) for c in range(3))
    teal = (r <= 24) & (g >= 40) & (g - r >= 40) & (abs(g - b) <= 16)
    near = cv2.dilate(teal.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
    mask = teal | near & (np.minimum(np.minimum(r, g), b) >= 112)
    mask[bottom:] = False
    mask = cv2.dilate(mask.astype(np.uint8), np.ones((5, 5), np.uint8))  # the glow's soft edge too
    return cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))  # holes inside dense kanji


def render(number, items):
    data = gfx.source(f"n{number}")
    original = tim.read_tim(data)[0]
    rgb = np.array(original)
    mask = lettering(rgb, NOTICE_Y if number == CARDS[-1] else original.height)
    for x0, y0, x1, y1 in ERASE.get(number, []):
        mask[y0:y1, x0:x1] = 1
    image = Image.fromarray(np.ascontiguousarray(cv2.inpaint(rgb[:, :, ::-1].copy(), mask, 3, cv2.INPAINT_TELEA)[:, :, ::-1]))
    for item in items:
        image = gfx.paint(image, item, STYLES)
    return gfx.encode(data, image)


def main(args):
    shots = []
    for number, items in cards().items():
        data = render(number, items)
        gfx.save(f"n{number}", data)
        shots.append(tim.read_tim(data)[0])
    if "--sheet" in args:
        for page in range(0, len(shots), 4):
            sheet = Image.new("RGB", (1288, 964), (90, 0, 90))
            for n, shot in enumerate(shots[page:page + 4]):
                sheet.paste(shot.resize((640, 480), Image.NEAREST), (n % 2 * 644, n // 2 * 484))
            sheet.save(ROOT / f"work/gfx/credits{page // 4}.png")
    print(f"{len(shots)} credit cards")


if __name__ == "__main__":
    main(sys.argv[1:])
