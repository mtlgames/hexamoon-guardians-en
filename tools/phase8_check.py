"""The phase 8 gate: the built discs boot, every string was drawn by the game, every QA sheet has a passed verdict.

    python -X utf8 tools/phase8_check.py

The runs come first (docs/re/debug.md): tools/view.py, tour.py, movie_tour.py, menus.py, qa_init.py and the review.
- smoke boot of both discs;
- textcover.py: every string of the build was read by the game's text parser (work/qa/cover);
- qa_gate.py: a current ok or fixed verdict for every sheet, all of them from this build, and docs/polish.md ticked;
- centred.py: name plates and highlights hold their text in the middle;
- every kind of sheet is in the manifest.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import extract
import menus
import movies
import tour
from skill import SCRIPTS

ROOT = extract.ROOT
STEPS = {
    **{f"smoke, disc {n}": [f"{SCRIPTS}/emu.py", f"build/hexamoon_en_disc{n}.cue", "--out", f"work/qa/smoke{n}",
                            "--route", "tools/routes/boot.txt", "--smoke"] for n in (1, 2)},
    "strings drawn": [f"{SCRIPTS}/textcover.py", "work/qa/cover", "build/strings.tsv"],
    "visual QA": [f"{SCRIPTS}/qa_gate.py", "check", "work/qa/manifest.tsv", "work/qa/verdicts", "--polish", "docs/polish.md"],
    "centred text": ["tools/centred.py"],
}


def step(args):
    r = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout + r.stderr).strip()


def kinds():
    """Runs without a sheet in the manifest."""
    ids = [line.split("\t")[0] for line in (ROOT / "work/qa/manifest.tsv").read_text(encoding="utf-8").splitlines()]
    want = [f"{n}_s01" for n in tour.CASES] + [f"menus/{n}_s01" for n in menus.CASES]
    want += ["movies/" + r["movie"].replace("/", "_") for r in movies.table(movies.CUES)]
    missing = sorted(set(want) - set(ids))
    if not any(i.startswith("view/") for i in ids):
        missing.append("view/")
    return missing


def main():
    failed = False
    with ThreadPoolExecutor(len(STEPS)) as pool:
        for name, (status, said) in zip(STEPS, pool.map(step, STEPS.values())):
            lines = said.splitlines() or ["(no output)"]
            print(f"{name}: {'FAILED' if status else 'ok'}: " + ("\n".join(lines[-30:]) if status else lines[-1][:150]))
            failed |= bool(status)
    missing = kinds()
    if missing:
        print("no sheet of:", " ".join(missing))
    return failed or bool(missing)


if __name__ == "__main__":
    sys.exit(main())
