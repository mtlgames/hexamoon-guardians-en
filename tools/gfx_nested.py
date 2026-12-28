"""Pictures stored as ike streams inside other records (the battle maps, the credits): the phase 1 survey missed them.

    python -X utf8 tools/gfx_nested.py [OUT]     OUT (default work/qa/gfx/nested): index.tsv and contact sheets of
                                                 the distinct pictures that are not records of their own
    python -X utf8 tools/gfx_nested.py --fit N.. per picture number: copies, their packed bytes, and whether our
                                                 compressor's output fits the smallest of them

A nested picture is named n0030 (its number in that list) in gfx/*.json. tools/gfx.py gets its bytes from load(), and
tools/insert.py writes each redrawn picture, a nested one or a record, over every stream that holds a copy of it.
"""
import functools
import hashlib
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

import hexa_archive
import ike
import tim

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "work/nested"   # index.json and the pictures asked for so far, all made from the dump
INDEX_SHA = "1f9720531f78667f2bf73368deb26e124ab4d95d"   # index.json of the dumps in rom.sha1
CLASSES = {  # sheet name: (test on (width, height, TIM mode byte), thumbnail size, columns, rows)
    "ui": (lambda w, h, m: m == 8 or w == 320, 256, 5, 5),       # battle interface, map tiles, credits
    "portrait": (lambda w, h, m: m == 9 and (w, h) == (256, 256), 128, 10, 8),
}


def streams(data):
    """(record index, offset in the record, packed length, unpacked bytes) of every stream inside a record."""
    for i, record in enumerate(hexa_archive.records(data)):
        raw = hexa_archive.raw(data, record)
        at = raw.find(ike.MAGIC, 1)
        while at >= 0:
            try:
                length = 13 + (raw[at + 5] << 16 | raw[at + 6] | raw[at + 7] << 8)
                yield i, at, length, ike.decompress(raw[at:])
            except (ValueError, IndexError):  # the magic by chance
                pass
            at = raw.find(ike.MAGIC, at + 1)


@functools.cache
def index():
    """[{"sha": sha1 of the TIM, "own": whether a whole record holds it too, "sites": [[record, offset, packed
    length]]}] of every distinct picture inside records, in the order first met.

    The inserter and the gate both go by this list, so a cache that lost a copy would leave it Japanese and still
    pass: the cache is read only when it has the pinned digest, else the list is made from the dump again."""
    path = CACHE / "index.json"
    if path.exists() and hashlib.sha1(cached := path.read_bytes()).hexdigest() == INDEX_SHA:
        return json.loads(cached)
    out = derive(hexa_archive.BIN.read_bytes())
    text = json.dumps(out).encode()
    if (got := hashlib.sha1(text).hexdigest()) != INDEX_SHA:
        raise ValueError(f"the pictures inside records of {hexa_archive.BIN} have digest {got}, not INDEX_SHA: "
                         "another dump, or derive() changed")
    CACHE.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text)
    return out


def derive(data):
    """index() from the archive itself (minutes)."""
    own = {hashlib.sha1(hexa_archive.unpacked(data, r)).hexdigest() for r in hexa_archive.records(data)}
    found = {}
    for i, at, length, blob in streams(data):
        if blob[:4] == b"\x10\0\0\0":
            sha = hashlib.sha1(blob).hexdigest()
            found.setdefault(sha, {"sha": sha, "own": sha in own, "sites": []})["sites"].append([i, at, length])
    return list(found.values())


def numbered():
    """The pictures that are not records of their own: the number is the position."""
    return [p for p in index() if not p["own"]]


def blob(data, site):
    i, at, length = site
    return ike.decompress(hexa_archive.raw(data, hexa_archive.records(data)[i])[at:at + length])


def load(name):
    """The file with the bytes of nested picture `name` (n0030)."""
    path = CACHE / f"{name}.bin"
    picture = numbered()[int(name[1:])]
    if not path.exists() or hashlib.sha1(path.read_bytes()).hexdigest() != picture["sha"]:
        CACHE.mkdir(parents=True, exist_ok=True)
        path.write_bytes(blob(hexa_archive.BIN.read_bytes(), picture["sites"][0]))
    return path


def sheets(data, found, out):
    out.mkdir(parents=True, exist_ok=True)
    blobs = [blob(data, p["sites"][0]) for p in found]
    images = [tim.read_tim(b) for b in blobs]
    with (out / "index.tsv").open("w", encoding="utf-8", newline="\n") as listing:
        for n, (b, p, (image, _, vram)) in enumerate(zip(blobs, found, images)):
            places = " ".join(f"{i}@{at:x}" for i, at, _ in p["sites"])
            listing.write(f"{n}\t{image.width}x{image.height}\t{b[4]}\t{vram[0]},{vram[1]}\t{places}\n")
    for name, (wanted, cell, cols, rows) in CLASSES.items():
        picked = [(n, im) for n, (b, (im, _, _)) in enumerate(zip(blobs, images)) if wanted(*im.size, b[4])]
        per = cols * rows
        for page in range(0, len(picked), per):
            sheet = Image.new("RGB", (cols * (cell + 4), rows * (cell + 4)), (90, 0, 90))
            draw = ImageDraw.Draw(sheet)
            for slot, (n, image) in enumerate(picked[page:page + per]):
                x, y = slot % cols * (cell + 4), slot // cols * (cell + 4)
                thumb = image.copy()
                thumb.thumbnail((cell, cell))
                sheet.paste(thumb, (x, y))
                draw.rectangle((x, y, x + 34, y + 10), fill=(0, 0, 0))
                draw.text((x + 2, y), str(n), fill=(255, 255, 0))
            sheet.save(out / f"{name}{page // per:02d}.png")
        print(f"{name}: {len(picked)} pictures")


def main(args):
    data = hexa_archive.BIN.read_bytes()
    found = numbered()
    if args[:1] == ["--fit"]:
        records = hexa_archive.records(data)
        for n in map(int, args[1:]):
            sites = found[n]["sites"]
            i, at, length = sites[0]
            packed = ike.compress(blob(data, sites[0]), hexa_archive.raw(data, records[i])[at:at + length], room=0)
            lengths = sorted({length for _, _, length in sites})
            print(f"{n}: {len(sites)} copies, packed {lengths} bytes, ours {len(packed)}")
        return
    print(len(found), "distinct pictures inside records")
    sheets(data, found, Path(args[0]) if args else ROOT / "work/qa/gfx/nested")


if __name__ == "__main__":
    main(sys.argv[1:])
