"""The phase 7 gate: the English build holds every text, picture and subtitle, and writes nowhere else.

    python -X utf8 tools/phase7_check.py

- build.py, then tools/check.py (dump hashes, tests, and tools/gate.py: strict lint, boxes, every pointer and picture
  of the built banks, the write log, leftover Japanese) and tools/phase6_check.py (lines reviewed, surveyed pictures
  drawn, subtitle table);
- docs/polish.md has no open item; no redraw changes pixels outside its lettering (tools/gfx_outside.py);
- both built discs, unpacked again: only the program and HEXAMOON.BIN differ from the originals, and they are the
  files of work/en.
"""
import hashlib
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import extract
import gfx_outside

ROOT = extract.ROOT
EN = ROOT / "work/en"


def step(*args):
    r = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    said = (r.stdout + r.stderr).strip()
    return [f"{args[0]} failed:\n{said[-4000:]}"] if r.returncode else [], f"{args[0]}: {said.splitlines()[-1][:150]}"


def sha1(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha1").hexdigest()


def disc(number):
    """The built disc unpacked again against the original tree."""
    sys.path.insert(0, str(ROOT))
    import build
    with tempfile.TemporaryDirectory(dir=ROOT / "work") as tmp:
        cue = ROOT / f"build/hexamoon_en_disc{number}.cue"
        subprocess.run([build.tool("dumpsxiso"), "-x", "tree", "-s", "layout.xml", str(cue)], cwd=tmp, check=True,
                       capture_output=True)
        old, new = ROOT / f"work/disc{number}/tree", Path(tmp) / "tree"
        files = {p.relative_to(old).as_posix() for p in old.rglob("*") if p.is_file()}
        got = {p.relative_to(new).as_posix() for p in new.rglob("*") if p.is_file()}
        bad = [f"disc {number}: files differ in number: {sorted(files ^ got)[:5]}"] if files != got else []
        ours = {f"SLPS_026.4{number}": EN / f"SLPS_026.4{number}", "HEXAMOON.BIN": EN / "HEXAMOON.BIN"}
        for name in sorted(files & got):
            want = sha1(ours.get(name, old / name))
            if sha1(new / name) != want:
                bad.append(f"disc {number}: {name} is not the file that was meant to be there")
        return bad, f"disc {number}: {len(files)} files, only {', '.join(sorted(ours))} replaced"


def main():
    bad = []

    def tell(found, line):
        print(f"{'FAIL' if found else 'ok  '} {line}", flush=True)
        bad.extend(found)
    found, line = step("build.py")
    tell(found, line)
    if found:
        print("\n".join(bad))
        return 1
    for tool in ("tools/check.py", "tools/phase6_check.py"):
        tell(*step(tool))
    open_items = [l for l in (ROOT / "docs/polish.md").read_text(encoding="utf-8").splitlines() if l.startswith("- [ ]")]
    tell(open_items, f"docs/polish.md: {len(open_items)} open")
    outside = [f"row {s['row']}: pixels changed outside the lettering" for s, _, _ in gfx_outside.check()]
    tell(outside, f"pictures: {len(outside)} change outside their lettering")
    with ThreadPoolExecutor(2) as pool:
        for result in pool.map(disc, (1, 2)):
            tell(*result)
    print("\n".join(bad))
    print("phase 7: " + (f"{len(bad)} problems" if bad else "ok"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
