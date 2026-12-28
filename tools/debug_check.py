"""Phase 2 check: every scene of tools/debug/scenes.tsv is reached from a cold boot (docs/re/debug.md), and the
string viewer shows another overlay's string in the game's own box.

`python -X utf8 tools/debug_check.py`: builds if there is no image, then scene_states.py regen into
work/states/scenes. A scene already proven with the same image, warp.lua and scene row is kept (--resume), and
misses get one more try, since emulator slots are shared and a starved run times out. --fresh regenerates all.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL

SCRIPTS = Path(SKILL) / "scripts"
ROM = "build/hexamoon_en_disc1.cue"
# shown over host scene 3000: "...Who's there...? Who's callin' me...?" and "...A girl...? Out of that crystal...?"
VIEW = ["1478_1010_00024", "1477_1100_00028"]


def py(*args):
    return subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT).returncode


def viewer():
    rows = (line.split("\t") for line in (ROOT / "work/en/addresses.tsv").read_text(encoding="utf-8").splitlines()[1:])
    at = {r[0]: int(r[1], 16) for r in rows}
    strings = [(int(i.split("_")[1]), at[i]) for i in VIEW]
    out = ROOT / "work" / "qa" / "viewer"
    spec = ",".join(f"{o}:{a:08X}" for o, a in strings)
    code = py(str(SCRIPTS / "emu.py"), ROM, "--out", str(out), "--script", "tools/debug/warp.lua",
              "--var", "SCENE='3000'", "--var", f"VIEW='{spec}'", "--var", "VIEWDIR='work/en'",
              "--var", "MASHN=200", "--frames", "4500",
              "--debugger")
    missing = [f"view_{o}_{a:08X}.png" for o, a in strings if not (out / f"view_{o}_{a:08X}.png").exists()]
    print("viewer:", "FAIL " + " ".join(missing) if code or missing else "ok")
    return code or bool(missing)


def main():
    if not ((ROOT / ROM).exists() and (ROOT / "work/en/addresses.tsv").exists()) and py("build.py"):
        return 1
    regen = [str(SCRIPTS / "scene_states.py"), "regen", "tools/debug/scenes.tsv", "--rom", ROM,
             "--warp", "tools/debug/warp.lua", "--out", "work/states/scenes", "--jobs", "3", "--frames", "8000",
             "--var", "MASHN=90", "--debugger"]
    if "--fresh" not in sys.argv:
        regen.append("--resume")
    code = py(*regen)
    if code:
        code = py(*regen, *([] if "--resume" in regen else ["--resume"]))
    return 1 if viewer() or code else 0


if __name__ == "__main__":
    sys.exit(main())
