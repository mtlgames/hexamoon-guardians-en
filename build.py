"""Build both discs: check the dumps, unpack them once into work/discN/, rebuild to build/hexamoon_en_discN.cue.

    python -X utf8 build.py

The two discs are built side by side. work/discN/tree stays pristine: later phases patch copies, never the tree.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "tools"))
import check_rom

DISCS = (1, 2)
OUT = "build/hexamoon_en_disc{}"


def tool(name):
    found = sorted((ROOT / "tools/mkpsxiso").glob(f"*/{name}*"))
    if not found:
        sys.exit(f"no {name}: run the skill's scripts/fetch_emu.py mkpsxiso")
    return str(found[0])


def run(cmd, cwd=ROOT):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise RuntimeError(f"{cmd[0]} exit {r.returncode}\n{r.stdout}{r.stderr}")


def original(disc):
    return ROOT / f"rom/Hexamoon Guardians (Japan) (Disc {disc}).cue"


def unpack(disc, root=ROOT):
    """-x is relative on purpose: dumpsxiso writes it verbatim into layout.xml."""
    work = f"work/disc{disc}"
    if (root / work / "layout.xml").exists():
        return
    (root / work).mkdir(parents=True, exist_ok=True)
    run([tool("dumpsxiso"), "-x", f"{work}/tree", "-s", f"{work}/layout.xml",
         str(original(disc))], cwd=root)


def pack(disc, root=ROOT, layout="layout.xml"):
    out = OUT.format(disc)
    run([tool("mkpsxiso"), "-y", "-o", f"{out}.bin", "-c", f"{out}.cue", f"work/disc{disc}/{layout}"],
        cwd=root)
    return f"{out}.cue"


def build(disc):
    import marker
    marker.layout(disc)
    return pack(disc, layout="marker.xml")


def main():
    import marker
    check_rom.check()
    (ROOT / "build").mkdir(exist_ok=True)
    with ThreadPoolExecutor(len(DISCS)) as pool:
        list(pool.map(unpack, DISCS))
        marker.prepare()
        for cue in pool.map(build, DISCS):
            print(cue)


if __name__ == "__main__":
    main()
