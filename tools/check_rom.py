"""check_rom.py: refuse to build from a dump that isn't the one listed in rom.sha1.

A wrong revision or an already-patched copy otherwise builds fine and breaks at random offsets in game.
Call check() at the top of build.py; run it alone to check a fresh dump. Exit 1 on a missing or wrong file.
The files are hashed side by side (hashlib lets go of the GIL)."""
import hashlib
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def problem(line):
    """What is wrong with one listed dump, or None."""
    want, name = line.split(None, 1)
    name = name.strip().lstrip("*")
    path = ROOT / name
    if not path.is_file():
        return f"missing {name}: copy your dump there (see README)"
    with open(path, "rb") as f:
        got = hashlib.file_digest(f, "sha1").hexdigest()
    if got != want.lower():
        return f"{name}: SHA-1 {got}, expected {want}. Wrong revision, a header, or already patched?"


def check(listing=ROOT / "rom.sha1"):
    lines = [l for l in listing.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]
    with ThreadPoolExecutor(2) as pool:
        bad = [p for p in pool.map(problem, lines) if p]
    if bad:
        sys.exit("\n".join(bad))


if __name__ == "__main__":
    check()
    print("rom ok")
