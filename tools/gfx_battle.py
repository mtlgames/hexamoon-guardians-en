"""English battle pictures: the attack names, unit plates and interface that every battle map carries (n0030..n0032).

    python -X utf8 tools/gfx_battle.py      build/gfx/n003?.bin and work/gfx/battle_n003?.png, words from gfx/battle.txt

All three are 4-bit sheets whose sprites pick their palette at run time, so only pixel indices change. Backgrounds are
rebuilt from cells and columns that carry no lettering; ink and outline keep the original colour numbers. Letters are
the dialogue font's (tools/latin.py) where they fit, else the small 3x7 font below.
"""
from collections import Counter

import numpy as np
from PIL import Image

import extract
import gfx
import latin
import tim

ROOT = extract.ROOT
PIXELS = 8 + 524 + 12  # header, 16x16 palette block, image block header
SMALL = {  # 7 rows (two more for a descender), "#" is ink
    "A": ".#. #.# #.# ### #.# #.# #.#", "B": "##. #.# #.# ##. #.# #.# ##.", "C": ".## #.. #.. #.. #.. #.. .##",
    "D": "##. #.# #.# #.# #.# #.# ##.", "E": "### #.. #.. ##. #.. #.. ###", "F": "### #.. #.. ##. #.. #.. #..",
    "G": ".## #.. #.. #.# #.# #.# .##", "H": "#.# #.# #.# ### #.# #.# #.#", "I": "### .#. .#. .#. .#. .#. ###",
    "J": "..# ..# ..# ..# ..# #.# .#.", "K": "#.# #.# ##. #.. ##. #.# #.#", "L": "#.. #.. #.. #.. #.. #.. ###",
    "M": "#.# ### ### #.# #.# #.# #.#", "N": "##. #.# #.# #.# #.# #.# #.#", "O": ".#. #.# #.# #.# #.# #.# .#.",
    "P": "##. #.# #.# ##. #.. #.. #..", "R": "##. #.# #.# ##. #.# #.# #.#", "S": ".## #.. #.. .#. ..# ..# ##.",
    "T": "### .#. .#. .#. .#. .#. .#.", "U": "#.# #.# #.# #.# #.# #.# ###", "V": "#.# #.# #.# #.# #.# #.# .#.",
    "W": "#.# #.# #.# #.# ### ### #.#", "Y": "#.# #.# #.# .#. .#. .#. .#.",
    "a": "... ... ##. ..# .## #.# .##", "b": "#.. #.. ##. #.# #.# #.# ##.", "c": "... ... .## #.. #.. #.. .##",
    "d": "..# ..# .## #.# #.# #.# .##", "e": "... ... .#. #.# ### #.. .##", "f": ".## .#. ### .#. .#. .#. .#.",
    "g": "... ... .## #.# #.# .## ..# ..# ##.", "h": "#.. #.. ##. #.# #.# #.# #.#", "i": "# . # # # # #",
    "j": ".# .. .# .# .# .# .# .# #.", "k": "#.. #.. #.# #.# ##. #.# #.#", "l": "# # # # # # #",
    "m": "..... ..... ##.#. #.#.# #.#.# #.#.# #.#.#", "n": "... ... ##. #.# #.# #.# #.#",
    "o": "... ... .#. #.# #.# #.# .#.", "p": "... ... ##. #.# #.# #.# ##. #.. #..", "r": "... ... #.# ##. #.. #.. #..",
    "s": "... ... .## #.. .#. ..# ##.", "t": ".#. .#. ### .#. .#. .#. ..#", "u": "... ... #.# #.# #.# #.# .##",
    "v": "... ... #.# #.# #.# #.# .#.", "w": "..... ..... #...# #.#.# #.#.# #.#.# .#.#.", "x": "... ... #.# #.# .#. #.# #.#",
    "y": "... ... #.# #.# #.# .## ..# ..# ##.", "z": "... ... ### ..# .#. #.. ###",
    "-": "... ... ... ### ... ... ...", "'": "# # . . . . .", "!": "# # # # # . #",
    "?": "##. ..# ..# .#. .#. ... .#.", " ": ". . . . . . .",
}


def small(text):
    """Ink of the small font: [(x, y)] and the width. One column between letters."""
    ink, x = [], 0
    for c in text:
        rows = SMALL[c].split()
        ink += [(x + dx, y) for y, row in enumerate(rows) for dx, on in enumerate(row) if on == "#"]
        x += len(rows[0]) + 1
    return ink, x - 1


def big(text):
    """Ink of the dialogue font, as the name plates draw it."""
    narrow = {**latin.GLYPHS, "M": (0x7F, 0x02, 0x0C, 0x02, 0x7F), " ": (0, 0)}
    ink, x = [], 0
    for c in text:
        for bits in narrow[c]:
            ink += [(x, y) for y in range(9) if bits >> y & 1]
            x += 1
        x += 1
    return ink, x - 1


def fitted(text, width):
    ink, wide = big(text)
    if wide > width:
        ink, wide = small(text)
    if wide > width:
        raise SystemExit(f"{text}: {wide}px, {width} there")
    return ink, wide


def stamp(px, ink, x, y, fill, outline, edge=True):
    """Ink at (x, y): the outline colour round it (a shadow only when not `edge`), then `fill`, one colour per row."""
    for dx, dy in ink:
        if edge:
            px[y + dy - 1:y + dy + 2, x + dx - 1:x + dx + 2] = outline
        else:
            px[y + dy + 1, x + dx + 1] = outline
    for dx, dy in ink:
        px[y + dy, x + dx] = fill[min(dy, len(fill) - 1)]


def common(cells, lettering):
    """Per pixel the colour most cells show that is not lettering; a pixel lettered in all takes its left neighbour."""
    stack = np.stack(cells)
    out = np.zeros(stack.shape[1:], np.uint8)
    for y in range(out.shape[0]):
        for x in range(out.shape[1]):
            plain = Counter(int(v) for v in stack[:, y, x] if v not in lettering)
            out[y, x] = plain.most_common(1)[0][0] if plain else out[y, x - 1]
    return out


def attacks(px, words):
    blank = [px[216:228, 128 * c:128 * c + 128].copy() for c in (1,)][0]
    for key, text in words.items():
        column, row = map(int, key.split(","))
        x, y = 128 * column, 12 * row
        px[y:y + 12, x:x + 128] = blank
        ink, wide = fitted(text, 124)
        stamp(px, ink, x + (128 - wide) // 2, y + (1 if max(d for _, d in ink) > 6 else 2), [0], 3, edge=False)


def units(px, words):
    ink_colours, fill = {1, 0xC, 0xD, 0xE, 0xF}, [0xF, 0xF, 0xF, 0xE, 0xE, 0xD, 0xD, 0xD, 0xD]
    spots = {key: (96 * int(key.split(",")[0]), 12 * int(key.split(",")[1])) for key in words}
    plate = common([px[y + 1:y + 11, x + 4:x + 94] for x, y in spots.values()], ink_colours)

    def name(x, y, text):
        ink, wide = fitted(text, 86)
        stamp(px, ink, x + 8 if wide <= 82 else x + (96 - wide) // 2, y + 2, fill, 1)

    for key, text in words.items():
        x, y = spots[key]
        px[y + 1:y + 11, x + 4:x + 94] = plate
        name(x, y, text)
    for y, key in ((224, "0,0"), (236, "0,1")):  # two more copies of the first two plates
        px[y + 1:y + 11, 116:206] = plate
        name(112, y, words[key])

    light = [0xF, 0xF, 0xF, 0xF, 0xF, 0xA, 0xA, 9, 9]
    px[93:103, 116:204] = px[81:91, 116:204]  # the highlighted plate, over the plain gradient bar above it
    stamp(px, fitted(words["0,0"], 86)[0], 120, 94, light, 1)
    framed = common([px[y + 2:y + 10, 116:204] for y in (152, 164, 176)], {1, 9, 0xA, 0xF})
    for y, key in ((152, "0,4"), (164, "0,5"), (176, "0,6")):
        px[y + 1:y + 11, 116:204] = framed[[0, 0, 1, 2, 3, 4, 5, 6, 7, 7]]
        stamp(px, fitted(words[key], 86)[0], 120, y + 2, light, 1)
    for y, key in ((188, "0,7"), (200, "0,8")):  # flat bands
        px[y:y + 12, 112:220] = px[y, 219]
        stamp(px, fitted(words[key], 86)[0], 118, y + 2, light, 1)
    px[212:216, 116:220] = px[212, 219]  # the top of a name cut off by the block's edge


def face(px, words):
    fill = [0xF, 0xF, 0xF, 0xF, 0xA, 0xA, 9, 9, 9]
    labels = [  # key, left edge, row of 12 from y 12, columns to clear
        ("move", 5, 0, (0, 31)), ("attack", 5, 1, (0, 31)), ("heal", 5, 2, (0, 31)), ("rescue", 5, 3, (0, 31)),
        ("status", 5, 4, (0, 31)), ("wait", 5, 5, (0, 31)), ("normal", 5, 6, (0, 46)), ("special", 5, 7, (0, 46)),
        ("deadly", 5, 8, (0, 46)), ("land", 33, 0, (31, 47)), ("air", 34, 1, (31, 47)), ("sea", 34, 2, (31, 47)),
        ("defense", 50, 0, (47, 100)), ("impact", 50, 1, (47, 100)), ("movement", 50, 2, (47, 100)),
        ("movetype", 50, 3, (47, 100)), ("baseattack", 50, 4, (47, 100)), ("basehit", 50, 5, (47, 100)),
        ("baseevade", 50, 6, (47, 100))]
    for key, x, row, (left, right) in labels:
        px[12 + 12 * row:24 + 12 * row, left:right] = 0
    for key, x, row, _ in labels:
        stamp(px, small(words[key])[0], x, 14 + 12 * row, fill, 1)
    # the round and six-sided marks: (centre x, top of the letters, word)
    for cx, top, key in ((132, 137, "physical"), (156, 137, "shock"), (182, 140, "physical"), (210, 140, "shock")):
        px[top - 2:top + 10, cx - 7:cx + 7] = px[top - 2:top + 10, cx - 8:cx - 7]
        ink, wide = small(words[key])
        stamp(px, ink, cx - wide // 2, top, fill, 1)
    # prompts: the plate behind the old lettering becomes its own commonest colour that is not lettering
    # prompts: the plate behind becomes its commonest colour that is not lettering; the second takes the first's
    def plain(x0, x1, y0, y1):
        return Counter(int(v) for v in px[y0:y1, x0:x1].flat if v not in (1, 8, 9, 0xA, 0xF)).most_common(1)[0][0]

    dark, grey = plain(4, 78, 195, 207), plain(190, 247, 211, 221)
    for (x0, x1, y0, y1), back, key in (((3, 78, 195, 207), dark, "confirm"), ((3, 98, 210, 222), dark, "direction"),
                                        ((190, 247, 211, 221), grey, "unavailable")):
        px[y0:y1, x0:x1] = back
        ink, wide = fitted(words[key], x1 - x0)
        stamp(px, ink, x0 + (x1 - x0 - wide) // 2, y0 + (y1 - y0 - 7) // 2, fill, 1)


def words():
    out = {}
    for line in (ROOT / "gfx/battle.txt").read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            sheet, key, text = line.split("\t")
            out.setdefault(sheet, {})[key] = text
    return out


def main():
    english = words()
    (ROOT / "work/gfx").mkdir(parents=True, exist_ok=True)
    for name, sheet, draw in (("n0030", "face", face), ("n0031", "attack", attacks), ("n0032", "unit", units)):
        data = bytearray(gfx.source(name))
        packed = np.frombuffer(bytes(data[PIXELS:PIXELS + 128 * 256]), np.uint8).reshape(256, 128)
        px = np.empty((256, 256), np.uint8)
        px[:, 0::2], px[:, 1::2] = packed & 15, packed >> 4
        draw(px, english[sheet])
        data[PIXELS:PIXELS + 128 * 256] = (px[:, 0::2] | px[:, 1::2] << 4).tobytes()
        gfx.save(name, bytes(data))
        tim.read_tim(bytes(data))[0].resize((1024, 1024), Image.NEAREST).save(ROOT / f"work/gfx/battle_{name}.png")
    print("3 battle pictures")


if __name__ == "__main__":
    main()
