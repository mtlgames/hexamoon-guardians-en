"""The game's menus on screen (docs/re/debug.md): work/qa/tour/menus/<case>_sNN.png.

    python -X utf8 tools/menus.py [--jp] [CASE ...]

Title, options, saving on an empty and a full card, loading, ten full slots with the widest times, the disc change with
the other disc really in the drive, a lost battle, and the test menus nobody reaches. --jp: the original discs, into
work/qa/tour_jp/menus. A case that never got to its screen (NEEDS) fails.
"""
import re
import shutil
import sys

from PIL import Image, ImageChops, ImageDraw

import extract
from skill import SCRIPTS

sys.path.append(SCRIPTS)
from pool import run_cmd, run_pool

ROOT = extract.ROOT
CARD = ROOT / "work/saves"
DOWNS = "300 down;" + "40 down;" * 9

# name: (Lua globals, frames, first frame after the warp to show, use the card with one save, Lua file)
CASES = {
    "title": ({"SCENE": "title", "EVERY": 20, "MENUKEYS": "60 down;60 down;60 down;60 up"}, 3000, 0, False),
    "options": ({"SCENE": "option", "EVERY": 15, "MENUKEYS": "100 right;60 left;60 down;60 right;60 left;60 down;60 right;"
                 "60 left;60 down;60 circle;60 down;60 circle;60 down;60 circle"}, 3800, 0, False),
    "load_empty": ({"SCENE": "load", "EVERY": 30}, 3600, 0, False),
    "save": ({"SCENE": "2000", "SAVEAS": 2000, "EVERY": 30}, 4700, 1100, False),
    "disc_change": ({"SCENE": "2000", "SAVEAS": 6000, "EVERY": 30, "SWAP": 2}, 5000, 1100, False),
    "load": ({"SCENE": "load", "EVERY": 30}, 3600, 0, True),
    "load_full": ({"SCENE": "load", "EVERY": 20, "FILL": 1, "MENUKEYS": DOWNS}, 3400, 0, True),
    "load_disc2": ({"SCENE": "load", "EVERY": 30, "FILL": 1, "SWAP": 2,
                    "MENUKEYS": "300 down;" + "40 down;" * 4 + "60 circle;900 circle;300 circle"}, 5200, 0, True),
    "save_full": ({"SCENE": "2000", "SAVEAS": 2000, "EVERY": 20, "FILL": 1}, 4700, 1100, True),
    "lost": ({"SCENE": "20300", "SEED": 5, "IDLESHOT": 6}, 16000, 0, False),
}
CASES |= {f"test_{s}": ({"SCENE": s, "EVERY": 30, "MENUKEYS": "200 down;60 down;60 circle;60 circle;60 right;60 circle"},
                        3600, 0, False) for s in ("3", "20000", "30000", "30001", "30100", "30101", "30102")}
NEEDS = {"save": "SAVE MENU", "save_full": "SAVE MENU", "disc_change": "load 6000", "load_disc2": "load 6000"}
COLS, ROWS = 3, 4


def disc(jp, n):
    return f"rom/Hexamoon Guardians (Japan) (Disc {n}).cue" if jp else f"build/hexamoon_en_disc{n}.cue"


def sheets(run, out, name, first):
    """Every frame that differs from the last twelve taken, twelve a sheet."""
    kept = []
    for path in sorted(run.glob("[mdni]*.png"), key=lambda p: p.stat().st_mtime_ns):
        number = re.search(r"\d+", path.stem)
        if number and int(number[0]) < first:
            continue
        image = Image.open(path).convert("RGB")
        if max(hi for _, hi in image.getextrema()) > 40 and all(
                image.size != seen.size or
                ImageChops.difference(image, seen).convert("L").point(lambda v: v > 40 and 1).histogram()[1] > 40
                for _, seen in kept[-12:]):
            kept.append((path, image))
    for old in out.glob(f"{name}_s*.png"):
        old.unlink()
    for n in range(0, len(kept), COLS * ROWS):
        part = kept[n:n + COLS * ROWS]
        sheet = Image.new("RGB", (COLS * 644, -(-len(part) // COLS) * 496), (64, 0, 64))
        draw = ImageDraw.Draw(sheet)
        for i, (path, image) in enumerate(part):
            x, y = i % COLS * 644, i // COLS * 496
            draw.text((x + 2, y + 1), f"{name} {path.stem}", fill=(255, 255, 0))
            sheet.paste(image.resize((640, 480), Image.NEAREST), (x, y + 14))
        sheet.save(out / f"{name}_s{n // (COLS * ROWS) + 1:02d}.png")
    return len(kept)


def main(args):
    jp = "--jp" in args
    names = [a for a in args if a != "--jp"] or list(CASES)
    base = ROOT / ("work/qa/tour_jp/_menus" if jp else "work/qa/cover/menus")
    out = ROOT / ("work/qa/tour_jp/menus" if jp else "work/qa/tour/menus")
    card = CARD / ("one_slot_jp.mcd" if jp else "one_slot.mcd")
    for folder in (base, out, CARD):
        folder.mkdir(parents=True, exist_ok=True)

    def run(name):
        values, frames, first, saved = CASES[name]
        folder = base / name
        for old in folder.glob("[mdni]*.png"):
            old.unlink()
        lua = "tour" if name == "lost" else "saves"
        cmd = [sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", str(ROOT / disc(jp, 1)), "--out", str(folder), "--debugger",
               "--frames", str(frames), "--script", str(ROOT / "tools/debug/warp.lua"),
               "--script", str(ROOT / f"tools/debug/{lua}.lua")]
        if saved:
            cmd += ["--sav", str(card)]
        for k, v in values.items():
            v = disc(jp, v) if k == "SWAP" else v
            cmd += ["--var", f"{k}={v}" if isinstance(v, int) else f"{k}='{v}'"]
        status = run_cmd(cmd, base / f"{name}.log", 400)
        text = (folder / "log.txt").read_text(encoding="utf-8", errors="replace")
        if NEEDS.get(name, "") not in text:
            print(f"{name}: never reached '{NEEDS[name]}'")
            return 1
        if name == "save" and not status:
            shutil.copy(folder / "memcard1.mcd", card)
        return status

    done = {}
    if "save" in names or not card.exists():  # its card is the fixture of the loading cases
        done |= run_pool(["save"], run)
    done |= run_pool([n for n in names if n != "save"], run, workers=8, cost=lambda n: CASES[n][1])
    for n in done:
        print(f"{n}\t{done[n]}\tpictures {sheets(base / n, out, n, CASES[n][2])}")
    return any(v.startswith("FAIL") for v in done.values())


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
