"""Cold-boot marker measurements. Cache only against identical inputs and proof files."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1, sha256
from pathlib import Path
import shutil
import subprocess
import sys

from skill import SCRIPTS
from marker import ROOT, OUT

SHOTS = ROOT/"work/qa/shots/markers"
SCRIPTS = Path(SCRIPTS)
LUA = ("tools/debug/warp.lua", "tools/debug/boxes.lua")
# scene, frames, additional Lua globals, proof shot
TOUR = {
    "slots": ("load", 2710, "PROBE='slots'", "probe"),
    "disc": ("1010", 3590, "PROBE='disc'", "probe"),
    "choice": ("2000", 3620, "PROBE='choice'", "probe"),
    "ascii": ("1010", 3560, "TORTURE=1", "ascii"),
    "error": ("1010", 3580, "PROBE='error'", "probe"),
    "debug": ("3", 2670, "", "final"),
    "dialogue": ("1010", 4810, "MASHN=185", "final"),
    "battle": ("20100", 4670, "MASHN=185", "final"),
    "recap": ("80000", 2770, "MASHN=185", "final"),
    "options": ("option", 2650, "", "final"),
    "card": ("load", 2710, "", "final"),
    "answer": ("save", 13820, "", "final"),
}


def digest(path):
    return sha256(path.read_bytes()).digest()


def job(name, key, fresh):
    scene, frames, var, shot = TOUR[name]
    out = ROOT/"work/qa/marker"/name
    proof = SHOTS/(name+".png")
    log = out/"log.txt"
    stamp = out/"inputs.sha256"
    def fingerprint():
        return sha256(key+repr(TOUR[name]).encode()+digest(proof)+digest(log)).hexdigest()

    if not fresh and all(p.exists() for p in (stamp,proof,log)) and stamp.read_text()==fingerprint():
        print(f"{name} cached", flush=True)
        return
    out.mkdir(parents=True,exist_ok=True)
    frame = out/(shot+".png")
    frame.unlink(missing_ok=True)
    log.unlink(missing_ok=True)
    args = [sys.executable, "-X", "utf8", SCRIPTS/"emu.py", "build/hexamoon_marker_disc1.cue",
            "--out", out, "--debugger", "--frames", str(frames), "--smoke", "--timeout", "1200",
            "--var", f"SCENE='{scene}'"]
    for script in LUA:
        args.extend(["--script",script])
    if var:
        args.extend(["--var",var])
    subprocess.run(args, check=True, cwd=ROOT)
    shutil.copyfile(frame,proof)
    stamp.write_text(fingerprint())
    print(name, "measured", flush=True)


def tour(fresh=False):
    SHOTS.mkdir(parents=True,exist_ok=True)
    key = b"".join(digest(p) for p in [OUT/"program.bin", OUT/"HEXAMOON.BIN",
                    ROOT/"build/hexamoon_marker_disc1.cue", *(ROOT/f for f in LUA), SCRIPTS/"emu.py"])
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda name: job(name,key,fresh), TOUR))


def disc_check(disc):
    base = ROOT/f"build/hexamoon_marker_disc{disc}"
    image = base.with_suffix(".bin")
    h = sha1()
    with image.open("rb") as f:
        for block in iter(lambda: f.read(1024*1024), b""):
            h.update(block)
    print(f"disc {disc} {h.hexdigest()}",flush=True)
    # Locate by sector payload, then compare the entire program and archive,
    # including all relocated banks. A pristine layout must fail here.
    with image.open("rb") as f:
        head = f.read(4*1024*1024)
        for path in (OUT/"program.bin", OUT/"HEXAMOON.BIN"):
            data = path.read_bytes()
            start = head.index(data[:2048])
            assert start%2352==24
            f.seek(start-24)
            for pos in range(0,len(data),2048):
                raw = f.read(2352)
                assert raw[24:2072] == data[pos:pos+2048], (path,pos)
    subprocess.run([sys.executable,"-X","utf8",SCRIPTS/"emu.py",base.with_suffix(".cue"),
                    "--out",ROOT/f"work/qa/marker/smoke{disc}", "--route","tools/routes/boot.txt",
                    "--smoke"], cwd=ROOT, check=True)


def smoke():
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(disc_check,(1,2)))


if __name__ == "__main__":
    smoke()
    tour("--fresh" in sys.argv)
