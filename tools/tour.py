"""Natural tour (docs/re/debug.md): the whole story played scene by scene from warps, a shot per message window.

    python -X utf8 tools/tour.py [--jp] [NAME ...]     runs (all without names), then their sheets

Runs land in work/qa/cover/tour/NAME (work/qa/tour_jp/_runs/NAME for --jp: the original discs). The windows' text was
judged on the viewer's sheets, so a sheet here takes one frame per picture above the window: work/qa/tour/NAME_s01.png.
A run is not repeated while its disc, the Lua and its row below are the same.
"""
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import cache
from hashlib import file_digest, sha1
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

import extract
import view
from skill import SCRIPTS

sys.path.append(SCRIPTS)
from pool import run_cmd, run_pool

ROOT = extract.ROOT
LUA = [ROOT / "tools/debug/warp.lua", ROOT / "tools/debug/tour.lua"]

# name: (scene, scene that ends the run, frames, Lua globals). Scenes that need their parent's pictures (2010, 3071,
# 3080, 5012, 5014, 5016, 6020, 8010) are played through the parent. A battle's _won run goes on into the scene behind it.
CASES = {
    "80000": (80000, 1010, 20000, {}), "1010": (1010, 1100, 40000, {}), "1100": (1100, 20100, 40000, {}),
    "2000": (2000, 2020, 60000, {}), "3001": (3001, 3010, 20000, {}), "3010": (3010, 3020, 20000, {}),
    "3070": (3070, 20300, 60000, {}), "5010": (5010, 5020, 70000, {}),
    "6010": (6010, 6030, 80000, {}), "8000": (8000, 8020, 90000, {}), "8020": (8020, 8030, 80000, {}),
    "9010": (9010, 10000, 40000, {}), "10000": (10000, 21700, 50000, {}), "10010": (10010, 10020, 50000, {}),
    "10020": (10020, 25000, 40000, {}),
    "credits": (25000, 1010, 17000, {"SNAP": 120, "IDLE": 99999}),
}
STORY = [2020, 2030, 2040, 2050, 20200, 3000, 3010, 3020, 3030, 3040, 3050, 3060, 3070, 4000, 4010, 4020, 4030, 4040,
         20400, 5000, 5010, 5020, 20500, 6000, 6010, 6030, 6040, 20600, 7000, 7010, 7020, 20700, 8000, 8020, 8030, 9000,
         20900]
CASES |= {str(a): (a, b, 40000, {}) for a, b in zip(STORY, STORY[1:]) if a < 10000 and str(a) not in CASES}
# battle: (scene that ends the _won run, highest event number its script takes)
BATTLES = {20100: (2000, 8), 20200: (3000, 4), 20300: (4000, 8), 20400: (5000, 8), 20500: (6000, 8), 20600: (7000, 2),
           20700: (8000, 8), 20900: (21000, 8), 21000: (21100, 1), 21100: (21200, 8), 21200: (21300, 8),
           21300: (21400, 1), 21400: (21500, 8), 21500: (9010, 8), 21700: (10010, 8)}
CASES |= {f"{b}_won": (b, stop, 30000, {"FORCE": 1, "LASTEVENT": last, "IDLE": 60}) for b, (stop, last) in BATTLES.items()
          if b not in (21400, 21700)}  # test maps without a word: won at once, nothing to show
CASES |= {f"{b}_play": (b, stop, 16000, {"GOD": 1, "SEED": n + 1, "IDLESHOT": 6})
          for n, (b, (stop, _)) in enumerate(BATTLES.items())}
JOBS = 8
TOP = 168                                # rows above the message window
COLS, ROWS = 3, 4


def folder(jp):
    return ROOT / ("work/qa/tour_jp/_runs" if jp else "work/qa/cover/tour")


def number(name):
    """The disc a case plays on: each disc has only its own movies."""
    scene = CASES[name][0]
    return 2 if 6000 <= scene < 20000 or 20600 <= scene < 22000 or scene == 25000 else 1


def disc(jp, n):
    return ROOT / (f"rom/Hexamoon Guardians (Japan) (Disc {n}).cue" if jp else f"build/hexamoon_en_disc{n}.cue")


@cache
def digest(path):
    with open(path, "rb") as f:
        return file_digest(f, "sha1").hexdigest()


def codes(log, jp):
    """TEXT <code> lines for textcover.py: the strings the parser read, by scene and address."""
    if jp:
        return []
    at = {}
    for key, address in view.addresses().items():
        at.setdefault(address, []).append(key)
    loaded, out = None, []
    for line in log.splitlines():
        if m := re.match(r"load (\d+) frame", line):
            loaded = m[1]
        elif m := re.match(r"text (\w+) frame", line):
            out += [k for k in at.get(m[1], []) if view.bank(k).split("_")[1:] == [loaded]]
    return sorted({view.code(k) for k in out})


def frames(run, credits):
    """The frames worth a look: the first window over each new picture, and the idle shots that differ."""
    kept, last = [], []
    for path in sorted(run.glob("[ni]*.png"), key=lambda p: p.stat().st_mtime_ns):
        image = Image.open(path).convert("RGB")
        if image.size[0] < 256:
            continue
        rows = 240 if credits else TOP
        top = image.crop((0, 0, image.width, rows * image.height // 240)).convert("L").resize((80, rows // 4))
        same, back = (12, 1) if credits else (120, 12)
        if any(sum(ImageChops.difference(top, seen).point(lambda v: v > 24 and 1).getdata()) < same for seen in last[-back:]):
            continue
        last.append(top)
        kept.append(path)
    return kept


def sheets(job):
    name, jp = job
    run = folder(jp) / name
    out = ROOT / ("work/qa/tour_jp" if jp else "work/qa/tour")
    for old in out.glob(f"{name}_s*.png"):
        old.unlink()
    kept = frames(run, name == "credits")
    for n in range(0, len(kept), COLS * ROWS):
        part = kept[n:n + COLS * ROWS]
        deep = -(-len(part) // COLS)
        sheet = Image.new("RGB", (COLS * 484, deep * 376), (64, 0, 64))
        draw = ImageDraw.Draw(sheet)
        for i, path in enumerate(part):
            x, y = i % COLS * 484, i // COLS * 376
            draw.text((x + 2, y + 1), f"{name} {path.stem}", fill=(255, 255, 0))
            sheet.paste(Image.open(path).convert("RGB").resize((480, 360), Image.LANCZOS), (x, y + 14))
        sheet.save(out / f"{name}_s{n // (COLS * ROWS) + 1:02d}.png")
    return len(kept)


def main(args):
    jp = "--jp" in args
    names = [a for a in args if a != "--jp"] or list(CASES)
    base = folder(jp)
    base.mkdir(parents=True, exist_ok=True)
    (ROOT / "work/qa/tour").mkdir(parents=True, exist_ok=True)
    lua = sha1(b"".join(p.read_bytes() for p in LUA)).hexdigest()

    def key(name):
        return sha1((lua + digest(disc(jp, number(name)).with_suffix(".bin")) + repr(CASES[name])).encode()).hexdigest()

    def run(name):
        scene, stop, length, extra = CASES[name]
        out = base / name
        for old in out.glob("[ni]*.png"):
            old.unlink()
        args = [sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", str(disc(jp, number(name))), "--out", str(out),
                "--debugger", "--frames", str(length),
                "--var", f"SCENE='{scene}'", "--var", f"STOP='{stop}'"]
        if number(name) == 2:
            args += ["--var", "DISC2=1"]
        for k, v in extra.items():
            args += ["--var", f"{k}={v}"]
        for p in LUA:
            args += ["--script", str(p)]
        status = run_cmd(args, base / f"{name}.log", 3000)
        log = out / "log.txt"
        text = log.read_text(encoding="utf-8", errors="replace")
        if codes(text, jp):
            log.write_text(text + "".join(f"TEXT {c}\n" for c in codes(text, jp)), encoding="utf-8")
        return status

    done = run_pool(names, run, workers=JOBS, key=key, marker=lambda n: base / f"{n}.done", cost=lambda n: CASES[n][2])
    with ProcessPoolExecutor(JOBS) as pool:
        kept = dict(zip(names, pool.map(sheets, [(n, jp) for n in names])))
    for n in names:
        text = (base / n / "log.txt").read_text(encoding="utf-8", errors="replace")
        loads = [m[1] for m in re.finditer(r"^(?:load|CHAIN) (\d+)", text, re.M)][1:]
        end = "chained" if "\nCHAIN" in text else "to the last frame"
        print(f"{n}\t{done[n]}\t{end}\twindows {len(re.findall('^WINDOW', text, re.M))}\tpictures {kept[n]}\t"
              f"movies {' '.join(re.findall('^MOVIE ([0-9]+)', text, re.M))}\tscenes {' '.join(dict.fromkeys(loads))}")
    return any(v.startswith("FAIL") for v in done.values())


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
