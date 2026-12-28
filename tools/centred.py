"""Text that has to sit in the middle of its box, measured on the screenshots: every name plate (tools/view.py) and the
options' ON and OFF highlights (tools/menus.py).

    python -X utf8 tools/centred.py

The skill's inkbox.py measures; more than 2 px between the left and the right margin fails, and so does a missing shot.
"""
import contextlib
import io
import sys

import extract
import view
from skill import SCRIPTS

sys.path.append(SCRIPTS)
import inkbox

ROOT = extract.ROOT
PLATE, OUTLINE = (11, 170, 62, 13), (24, 41, 0)                # inside the plate's border; its letters' outline
OPTIONS = ROOT / "work/qa/cover/menus/options"
HIGHLIGHTS = [("m00015.png", (176, 98, 26, 10)), ("m00120.png", (212, 98, 38, 10))]     # Vibration: ON, then OFF


def main():
    windows, _ = view.windows()
    first = {}
    for name, _, routine, _ in windows:
        first.setdefault(routine, name)
    first.pop(view.NO_PLATE, None)
    bad = []

    def measure(what, path, rect, **how):
        said = io.StringIO()
        if not path.exists():
            bad.append(f"{what}: no shot {path}")
            return
        with contextlib.redirect_stdout(said):
            status = inkbox.check(str(path), [rect], **how)
        if status:
            bad.append(f"{what}: {path.name} {said.getvalue().strip()}")

    for routine, name in sorted(first.items()):
        measure(f"plate {routine:08X}", view.RUNS / "shots" / f"{name}.png", PLATE, ink=OUTLINE, diff=12)
    for shot, rect in HIGHLIGHTS:
        measure("options", OPTIONS / shot, rect, ink=(255, 255, 255), diff=40)
    for line in bad:
        print(line)
    print(f"{len(first)} name plates and {len(HIGHLIGHTS)} highlights measured, {len(bad)} off centre or missing")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
