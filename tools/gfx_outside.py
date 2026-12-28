"""A redraw may change only its lettering: the pixels that differ from the original must lie on a clear area of the
picture's spec in gfx/*.json (MARGIN px round it, for outlines and shadows) or on a box of gfx/exceptions.tsv,
reviewed by eye. The pictures inside records have no clear areas and are not covered: their redraws were reviewed as
whole pictures (battle interface, credits).

    python -X utf8 tools/gfx_outside.py [--sheet]     exit 1 if any picture changes elsewhere (after insert's draw)

--sheet writes work/qa/outside.png: each failing picture with those pixels in magenta.
"""
import json
import sys

import cv2
import numpy as np
from PIL import Image

import extract
import gfx
import tim

ROOT = extract.ROOT
MARGIN = 3


def exceptions():
    """{survey row: [[x, y, w, h]]} of gfx/exceptions.tsv: places reviewed as lettering."""
    out = {}
    for line in (gfx.SPECS / "exceptions.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        row, x, y, w, h, _ = line.split("\t")
        out.setdefault(int(row), []).append([int(v) for v in (x, y, w, h)])
    return out


def outside(spec):
    """(built picture, mask of changed pixels outside the allowed areas)."""
    old = tim.read_tim(gfx.source(spec["file"]))[0].convert("RGB")
    new = tim.read_tim((ROOT / f"build/gfx/{spec['file']}.bin").read_bytes())[0].convert("RGB")
    clears = spec["clear"]
    allowed = np.zeros((old.height, old.width), np.uint8)
    for item in clears:
        allowed |= np.array(gfx.area(old.size, item))
    allowed = cv2.dilate(allowed, np.ones((2 * MARGIN + 1,) * 2, np.uint8))
    for x, y, w, h in exceptions().get(spec["row"], []):
        allowed[y:y + h, x:x + w] = 255
    changed = (np.array(old) != np.array(new)).any(axis=2)
    return new, changed & (allowed == 0)


def specs():
    """Every redrawn picture of gfx/*.json, with its group's named clear areas written out."""
    for path in sorted(gfx.SPECS.glob("*.json")):
        group = json.loads(path.read_text(encoding="utf-8"))
        for spec in group["images"]:
            if not spec.get("keep"):
                clears = spec["clear"]
                yield {**spec, "clear": group["clears"][clears] if isinstance(clears, str) else clears}


def check():
    """[(spec, picture, mask)] of the pictures that change outside."""
    out = []
    for spec in specs():
        image, mask = outside(spec)
        if mask.any():
            out.append((spec, image, mask))
    return out


def main(args):
    bad = check()
    for spec, _, mask in bad:
        ys, xs = np.nonzero(mask)
        print(f"row {spec['row']} {spec['file']}: {len(xs)} pixels outside, box "
              f"[{xs.min()}, {ys.min()}, {xs.max() - xs.min() + 1}, {ys.max() - ys.min() + 1}]")
    if "--sheet" in args and bad:
        width = max(i.width for _, i, _ in bad)
        sheet = Image.new("RGB", (width, sum(i.height + 4 for _, i, _ in bad)), (90, 0, 90))
        y = 0
        for _, image, mask in bad:
            px = np.array(image)
            px[mask] = (255, 0, 255)
            sheet.paste(Image.fromarray(px), (0, y))
            y += image.height + 4
        (ROOT / "work/qa").mkdir(exist_ok=True)
        sheet.save(ROOT / "work/qa/outside.png")
    print(f"{len(bad)} pictures change outside their areas")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
