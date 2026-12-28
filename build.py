"""Build both discs: check the dumps, unpack them once into work/discN/, patch copies, rebuild the images.

    python -X utf8 build.py            English: build/hexamoon_en_discN.cue (tools/insert.py)
    python -X utf8 build.py --marker   phase 5's marker text: build/hexamoon_marker_discN.cue (tools/marker.py)

The two discs are built side by side. work/discN/tree stays pristine: the patched files go to work/en or work/marker.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "tools"))
import check_rom

DISCS = (1, 2)
OUT = "build/hexamoon_{}_disc{}"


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


def pack(disc, root=ROOT, layout="layout.xml", name="en"):
    out = OUT.format(name, disc)
    run([tool("mkpsxiso"), "-y", "-o", f"{out}.bin", "-c", f"{out}.cue", f"work/disc{disc}/{layout}"],
        cwd=root)
    return f"{out}.cue"


def main(args):
    marking = "--marker" in args
    check_rom.check()
    (ROOT / "build").mkdir(exist_ok=True)
    with ThreadPoolExecutor(len(DISCS)) as pool:
        list(pool.map(unpack, DISCS))
        import marker
        folder = "marker" if marking else "en"
        if marking:
            marker.prepare()
        else:
            import insert
            insert.prepare()

        def build(disc):
            marker.layout(disc, folder)
            return pack(disc, layout=folder + ".xml", name=folder)
        for cue in pool.map(build, DISCS):
            print(cue)


if __name__ == "__main__":
    main(sys.argv[1:])
