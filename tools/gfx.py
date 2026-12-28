"""English versions of the graphics that carry Japanese text (docs/re/graphics.md).

    python -X utf8 tools/gfx.py [GROUP ...]      gfx/<group>.json -> build/gfx/<file>.bin and work/gfx/en/<row>.png
    python -X utf8 tools/gfx.py --sheet GROUP    also work/gfx/<group>.png, Japanese beside English at 2x

A group file is {"styles": {NAME: [LAYER..]}, "images": [IMAGE..]}. Coordinates are pixels of the image. Optional:
"fonts": {STYLE NAME: TEXT keys every text of that style starts from}, "clears": {NAME: [CLEAR..]} (then "clear": NAME).
IMAGE  {"row": survey row, "file": archive record as index_id (see source()),"jp": .., "en": .., "clear": [CLEAR..], "text": [TEXT..]}
       An image that needs no drawing: {"row", "file", "jp", "keep": "why"}.
CLEAR  {"rect": [x, y, w, h]} plus one of
         "flat": [r, g, b]                    paint it over
         "ink": {"dark": N} or {"light": N}   inpaint the pixels darker (lighter) than N and "grow" (1) pixels round them
         "ink": "all"                         inpaint the whole rectangle
         "from": [x, y]                       copy the same-sized rectangle from there
         "common": [file, ..]                 the colour most of these images share at each pixel, inpainting where all differ
       "poly": [[x, y]..] in place of "rect" for a slanted area.
TEXT   {"text": "A\\nB", "font": file in fonts/, "size": px, "style": NAME, "at": [x, y], "anchor": "mm", "align": "center",
        "weight": 700 (variable fonts), "xscale": 1, "angle": degrees counter-clockwise, "skew": x shift per y,
        "leading": extra px between lines, "clip": [x, y, w, h], "quad": [[x, y] top left, top right, bottom right,
        bottom left] (fits the text into that shape; then "at" is not used), "under": [[[x, y]..]..] (areas in
        front of the text that keep the original pixels)}
LAYER  {"fill": [r, g, b] or [[r, g, b] top, .., [r, g, b] bottom], "grow": px, "blur": px, "dx": px, "dy": px,
        "alpha": 1}, drawn first to last.

Untouched pixels keep their palette index. New colours go into palette entries no pixel uses any more, never into a
colour of 0000 (the console's transparent black), so the file keeps its size and format.
"""
import functools
import hashlib
import json
import os
import struct
import sys

import cv2
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import extract
import gfx_nested
import hexa_archive
import tim

ROOT = extract.ROOT
SPECS, TIMS, SHOTS = ROOT / "gfx", ROOT / "build/gfx", ROOT / "work/gfx/en"
SS = 4  # lettering is drawn at 4x and scaled down


def area(shape, item):
    mask = Image.new("L", shape, 0)
    draw = ImageDraw.Draw(mask)
    if "poly" in item:
        draw.polygon([tuple(p) for p in item["poly"]], fill=255)
    else:
        x, y, w, h = item["rect"]
        draw.rectangle((x, y, x + w - 1, y + h - 1), fill=255)
    return mask


@functools.cache
def archived():
    """(the archive's bytes, its records), from the unpacked disc."""
    data = hexa_archive.BIN.read_bytes()
    return data, hexa_archive.records(data)


def source(name):
    """The original bytes of a picture: an archive record (0235_29000: index, file id) or a picture inside records
    (n0030)."""
    if name.startswith("n"):
        return gfx_nested.load(name).read_bytes()
    index, file_id = map(int, name.split("_"))
    data, records = archived()
    if records[index][0] != file_id:
        raise ValueError(f"{name}: record {index} of the archive has id {records[index][0]}")
    return hexa_archive.unpacked(data, records[index])


@functools.cache
def common(files):
    """(colour per pixel that most files agree on within a small tolerance, whether 3 of them, or all, do)."""
    stack = np.stack([np.array(tim.read_tim(source(f))[0]) for f in files]).astype(int)
    near = np.stack([(np.abs(stack - one).max(axis=3) <= 12).sum(axis=0) for one in stack])
    best = near.argmax(axis=0)
    rows, cols = np.indices(best.shape)
    return stack[best, rows, cols].astype(np.uint8), near.max(axis=0) >= min(3, len(files))


def clear(image, item):
    mask = np.array(area(image.size, item)) > 0
    px = np.array(image)
    if "flat" in item:
        px[mask] = item["flat"]
    elif "from" in item:
        (x, y, w, h), (sx, sy) = item["rect"], item["from"]
        px[y:y + h, x:x + w] = np.array(image)[sy:sy + h, sx:sx + w]
    elif "common" in item:
        shared, sure = common(tuple(item["common"]))
        px[mask] = shared[mask]
        hole = cv2.morphologyEx((mask & ~sure).astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
        px = cv2.inpaint(px[:, :, ::-1].copy(), hole, 3, cv2.INPAINT_TELEA)[:, :, ::-1]
    else:
        if item["ink"] != "all":
            (kind, limit), = item["ink"].items()
            grey = px.astype(int).sum(axis=2) // 3
            hit = (grey < limit if kind == "dark" else grey > limit) & mask
            grow = item.get("grow", 1)
            mask = cv2.dilate(hit.astype(np.uint8), np.ones((2 * grow + 1,) * 2, np.uint8)).astype(bool) & mask
        px = cv2.inpaint(px[:, :, ::-1].copy(), mask.astype(np.uint8), item.get("radius", 3), cv2.INPAINT_TELEA)[:, :, ::-1]
    return Image.fromarray(np.ascontiguousarray(px))


def lettering(size, item):
    """The text as a mask, SS times the image's size."""
    font = ImageFont.truetype(ROOT / "fonts" / item["font"], round(item["size"] * SS))
    if "weight" in item:
        font.set_variation_by_axes([item["weight"]])
    lines = item["text"].split("\n")
    ascent, descent = font.getmetrics()
    step = ascent + descent + round(item.get("leading", 0) * SS)
    widths = [font.getlength(line) for line in lines]
    pad = 8 * SS
    block = Image.new("L", (int(max(widths)) + 2 * pad, step * len(lines) + 2 * pad), 0)
    draw = ImageDraw.Draw(block)
    for n, line in enumerate(lines):
        slack = max(widths) - widths[n]
        x = {"left": 0, "center": slack / 2, "right": slack}[item.get("align", "center")]
        draw.text((pad + x, pad + n * step), line, font=font, fill=255)
    ink = block.getbbox()
    block = block.crop(ink)
    if "quad" in item:
        w, h = block.size
        source = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
        target = np.float32(item["quad"]) * SS
        full = cv2.warpPerspective(np.array(block), cv2.getPerspectiveTransform(source, target),
                                   (size[0] * SS, size[1] * SS), flags=cv2.INTER_AREA)
        return Image.fromarray(full)
    if item.get("xscale", 1) != 1:
        block = block.resize((round(block.width * item["xscale"]), block.height), Image.LANCZOS)
    if item.get("skew"):
        k = item["skew"]
        extra = int(abs(k) * block.height) + 1
        block = block.transform((block.width + extra, block.height), Image.AFFINE,
                                (1, k, -extra if k > 0 else 0, 0, 1, 0), Image.BICUBIC)
    if item.get("angle"):
        block = block.rotate(item["angle"], Image.BICUBIC, expand=True)
    x, y = item["at"][0] * SS, item["at"][1] * SS
    across, down = item.get("anchor", "mm")
    x -= {"l": 0, "m": block.width / 2, "r": block.width}[across]
    y -= {"t": 0, "m": block.height / 2, "b": block.height}[down]
    full = Image.new("L", (size[0] * SS, size[1] * SS), 0)
    full.paste(block, (round(x), round(y)))
    return full


def paint(image, item, styles):
    ink = lettering(image.size, item)
    box = ink.getbbox()
    if not box:
        raise ValueError(f"{item['text']!r} is outside the image")
    keep = Image.new("L", image.size, 255)
    if "clip" in item:
        keep = area(image.size, {"rect": item["clip"]})
    for poly in item.get("under", []):
        ImageDraw.Draw(keep).polygon([tuple(p) for p in poly], fill=0)
    for layer in styles[item["style"]]:
        mask = ink
        if layer.get("grow"):
            r = round(layer["grow"] * SS)
            disc = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
            mask = Image.fromarray(cv2.dilate(np.array(ink), disc))
        if layer.get("blur"):
            mask = mask.filter(ImageFilter.GaussianBlur(layer["blur"] * SS))
        mask = ImageChops.offset(mask, round(layer.get("dx", 0) * SS), round(layer.get("dy", 0) * SS))
        mask = mask.resize(image.size, Image.BOX).point(lambda v, a=layer.get("alpha", 1): round(v * a))
        fill = np.array(layer["fill"], float)
        if fill.ndim == 1:
            colour = np.broadcast_to(fill, (image.height, 3))
        else:
            at = (np.arange(image.height) + 0.5 - box[1] / SS) / max(1, (box[3] - box[1]) / SS) * (len(fill) - 1)
            colour = np.stack([np.interp(at, range(len(fill)), fill[:, c]) for c in range(3)], axis=1)
        flood = np.broadcast_to(colour[:, None, :], (image.height, image.width, 3)).round().astype(np.uint8)
        image = Image.composite(Image.fromarray(np.ascontiguousarray(flood)), image, ImageChops.multiply(mask, keep))
    return image


def to_555(rgb):
    r, g, b = (np.asarray(rgb).astype(int) >> 3).T
    return (r | g << 5 | b << 10).T


def encode(data, image):
    """The 8-bit or one-palette 4-bit TIM `data` showing `image` instead; same size, same format."""
    flags, length = struct.unpack_from("<II", data, 4)
    _, _, colours, rows = struct.unpack_from("<4H", data, 12)
    four = flags == 8
    if flags not in (8, 9) or (four and rows != 1):
        raise ValueError("only 8-bit TIMs, and 4-bit ones with one palette")
    palette = np.array(struct.unpack_from(f"<{colours}H", data, 20))
    start = 8 + length + 12
    if four:
        pairs = np.frombuffer(data, np.uint8, image.width * image.height // 2, start)
        old = np.stack([pairs & 15, pairs >> 4], axis=1).reshape(image.height, image.width)
    else:
        old = np.frombuffer(data, np.uint8, image.width * image.height, start).reshape(image.height, image.width)
    want = to_555(np.array(image))
    changed = want != palette[old] & 0x7FFF
    new = old.copy()
    if changed.any():
        used = np.zeros(colours, bool)
        used[np.unique(old[~changed])] = True
        solid = palette != 0
        free = [i for i in np.flatnonzero(~used) if i and i < 256]
        distinct = np.unique(want[changed])
        exact = set((palette[used & solid] & 0x7FFF).tolist())
        missing = [v for v in distinct.tolist() if v not in exact]
        stp = 0x8000 if (palette[solid] >> 15).mean() > 0.5 else 0
        if len(missing) > len(free) and free:
            pixels = np.array([tim.colour(v) for v in want[changed].tolist() if v not in exact], np.uint8)
            reduced = Image.fromarray(pixels[None]).quantize(len(free), Image.MEDIANCUT).convert("RGB")
            missing = np.unique(to_555(np.array(reduced)[0])).tolist()[:len(free)]
        for i, v in zip(free, missing):
            palette[i] = v | stp or 0x8000  # plain 0000 would be transparent
            used[i] = True
        pick = np.flatnonzero(used & (palette != 0))
        rgb = np.array([tim.colour(int(v)) for v in palette[pick]], int)
        lookup = {}
        for v in distinct.tolist():
            lookup[v] = pick[((rgb - np.array(tim.colour(v))) ** 2).sum(axis=1).argmin()]
        new[changed] = [lookup[v] for v in want[changed].tolist()]
    out = bytearray(data)
    struct.pack_into(f"<{colours}H", out, 20, *palette.tolist())
    if four:
        new = new[:, 0::2] | new[:, 1::2] << 4
    out[start:start + new.size] = new.tobytes()
    return bytes(out)


def render(spec, group):
    """(original image, new TIM bytes) for one image of a group."""
    data = source(spec["file"])
    original = tim.read_tim(data)[0]
    image = original
    todo = spec.get("clear", [])
    for item in group["clears"][todo] if isinstance(todo, str) else todo:
        image = clear(image, item)
    for item in spec.get("text", []):
        image = paint(image, {**group.get("fonts", {}).get(item["style"], {}), **item}, group["styles"])
    return original, encode(data, image)


@functools.cache
def by_content():
    """{sha1 of a record's unpacked bytes: [names]} of the whole archive. Unpacking it takes half a minute, so the
    result is kept in work/nested/records.json under the archive's own sha1."""
    data, records = archived()
    stamp, path = hashlib.sha1(data).hexdigest(), gfx_nested.CACHE / "records.json"
    try:
        kept = json.loads(path.read_text(encoding="utf-8"))
        if kept["archive"] == stamp and sum(map(len, kept["names"].values())) == len(records):
            return kept["names"]
    except (OSError, ValueError, KeyError):
        pass
    names = {}
    for index, record in enumerate(records):
        sha = hashlib.sha1(hexa_archive.unpacked(data, record)).hexdigest()
        names.setdefault(sha, []).append(f"{index:04d}_{record[0]}")
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(f"records.{os.getpid()}.tmp")
    part.write_text(json.dumps({"archive": stamp, "names": names}), encoding="utf-8")
    part.replace(path)
    return names


def copies(name):
    """The names of every record that holds the same picture, `name` among them: the archive holds some two or three
    times. A nested picture that no record holds is its own only name."""
    return by_content().get(hashlib.sha1(source(name)).hexdigest(), [name])


def save(name, data):
    """Write one redrawn file under its own name and that of every identical copy."""
    TIMS.mkdir(parents=True, exist_ok=True)
    for copy in copies(name):
        (TIMS / f"{copy}.bin").write_bytes(data)


def main(args):
    sheet = "--sheet" in args
    names = [a for a in args if a != "--sheet"] or sorted(p.stem for p in SPECS.glob("*.json"))
    SHOTS.mkdir(parents=True, exist_ok=True)
    for name in names:
        group = json.loads((SPECS / f"{name}.json").read_text(encoding="utf-8"))
        pairs = []
        for spec in group["images"]:
            if "keep" in spec:
                continue
            original, data = render(spec, group)
            save(spec["file"], data)
            english = tim.read_tim(data)[0]
            english.save(SHOTS / f"{spec['row']:04d}.png")
            pairs.append((original, english))
        if sheet and pairs:
            wide = max(a.width for a, _ in pairs)
            out = Image.new("RGB", (wide * 2 + 4, sum(a.height + 4 for a, _ in pairs)), (90, 0, 90))
            y = 0
            for a, b in pairs:
                out.paste(a, (0, y))
                out.paste(b, (wide + 4, y))
                y += a.height + 4
            out.resize((out.width * 2, out.height * 2), Image.NEAREST).save(ROOT / f"work/gfx/{name}.png")
        print(f"{name}: {len(pairs)} images")


if __name__ == "__main__":
    main(sys.argv[1:])
