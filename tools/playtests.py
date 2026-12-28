"""Seed play.py from English cold boots, then check the reports against the release discs."""
import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import tour
from skill import SCRIPTS

SCENES = {f"ep{i:02d}": max(1010, i * 1000) for i in range(1, 11)}
SCENES["battle"] = 20100
BASE = Path("work/qa/play")


def session(name, start, hashes):
    scene = SCENES[name]
    disc = 2 if 6000 <= scene <= 10000 else 1
    cue = tour.disc(False, disc)
    folder = BASE / name
    state = folder / "warp.state"
    stamp = folder / "candidate.json"
    expected = dict(scene=scene, disc=disc, sha1=hashes[disc])
    if start:
        folder.mkdir(parents=True, exist_ok=True)
        if stamp.exists() or (folder / "0000.png").exists():
            raise FileExistsError(folder)
        args = [sys.executable, "-X", "utf8"]
        result = subprocess.run([*args, Path(SCRIPTS) / "emu.py", cue, "--out", folder / "boot", "--debugger",
                                 "--script", "tools/debug/warp.lua", "--frames", "16000", "--state-out", state,
                                 "--var", f"SCENE={scene}", "--var", "SCENE_FLAG=0x80073338",
                                 "--var", f"SCENE_VAL={scene % 256}", "--var", "HOLD=120",
                                 *(["--var", "DISC2=1"] if disc == 2 else [])], capture_output=True)
        if result.returncode or b"SCENE_OK" not in (folder / "boot/log.txt").read_bytes():
            raise RuntimeError((name, result.stdout[-500:], result.stderr[-500:]))
        subprocess.run([*args, Path(SCRIPTS) / "play.py", folder, "--rom", cue, "--state", state, "--wait", "60"],
                       check=True)
        stamp.write_text(json.dumps(expected), encoding="utf-8")
    else:
        if json.loads(stamp.read_text()) != expected:
            raise ValueError(f"Stale playtest: {folder}")
        report = (folder / "report.md").read_text(encoding="utf-8")
        if "### Issues" not in report or not (folder / "0001.png").exists():
            raise ValueError(f"Incomplete playtest: {folder}")
        issues = report.split("### Issues", 1)[1].split("###", 1)[0].strip()
        if issues.rstrip(".").lower() != "none":
            findings = [line[6:].strip() for line in issues.splitlines() if line.startswith("- [ ] ")]
            closed = [line for line in Path("docs/bugs.md").read_text(encoding="utf-8").splitlines()
                      if line.startswith("- [x] ")]
            if not findings or any(not any(item in line for line in closed) for item in findings):
                raise ValueError(f"File and resolve playtester issues in docs/bugs.md: {folder}")
        print(name, expected["sha1"], "played")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", action="store_true", help="create new sessions instead of verifying them")
    parser.add_argument("names", nargs="*")
    options = parser.parse_args()
    with ThreadPoolExecutor(4) as pool:
        hashes = dict(zip((1, 2), pool.map(tour.digest, [tour.disc(False, d).with_suffix(".bin") for d in (1, 2)])))
        list(pool.map(lambda name: session(name, options.start, hashes), options.names or SCENES))
