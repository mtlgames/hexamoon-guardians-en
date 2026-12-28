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
# host scene 3000, strings of overlays 1010 and 1100 (record id : RAM address)
VIEW = [(1010, 0x800DE4A4), (1100, None)]


def py(*args):
    return subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT).returncode


def first_string(overlay):
    """RAM address of the overlay's first line of dialogue (the first full-width ellipsis or kana string)."""
    blob = next((ROOT / "work" / "unpacked").glob(f"1[45]??_{overlay}.bin")).read_bytes()
    for at in range(36, len(blob), 4):
        if blob[at] in (0x81, 0x82) and blob[at - 1] == 0:
            return 0x800DE480 + at
    raise SystemExit(f"no dialogue in overlay {overlay}")


def viewer():
    strings = [(o, a or first_string(o)) for o, a in VIEW]
    out = ROOT / "work" / "qa" / "viewer"
    spec = ",".join(f"{o}:{a:08X}" for o, a in strings)
    code = py(str(SCRIPTS / "emu.py"), ROM, "--out", str(out), "--script", "tools/debug/warp.lua",
              "--var", "SCENE='3000'", "--var", f"VIEW='{spec}'", "--var", "MASHN=200", "--frames", "4500",
              "--debugger")
    missing = [f"view_{o}_{a:08X}.png" for o, a in strings if not (out / f"view_{o}_{a:08X}.png").exists()]
    print("viewer:", "FAIL " + " ".join(missing) if code or missing else "ok")
    return code or bool(missing)


def main():
    if not (ROOT / ROM).exists() and py("build.py"):
        return 1
    if not (ROOT / "work" / "unpacked").exists() and py("tools/hexa_archive.py", "work/unpacked"):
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
