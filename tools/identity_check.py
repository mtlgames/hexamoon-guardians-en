"""Phase 3 integration test. Rebuild both original discs from scratch and compare every byte."""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import build
import check_rom


def compare(original, rebuilt):
    offset = 0
    with original.open("rb") as src, rebuilt.open("rb") as dst:
        while True:
            a, b = src.read(1024 * 1024), dst.read(1024 * 1024)
            if a != b:
                index = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
                raise AssertionError(f"{rebuilt.name} differs from {original.name} at byte {offset + index:#x}")
            if not a:
                return offset
            offset += len(a)


def verify(disc):
    # Never consume cached layouts or overwrite a translated build.
    with TemporaryDirectory(dir=ROOT / "work") as tmp:
        root = Path(tmp)
        (root / "build").mkdir()
        build.unpack(disc, root)
        cue = root / build.pack(disc, root)
        original = build.original(disc)
        rebuilt = cue.with_suffix(".bin")
        expected = original.read_text(encoding="ascii").replace(original.with_suffix(".bin").name, rebuilt.name)
        actual = cue.read_text(encoding="ascii")
        if [line.split() for line in actual.splitlines()] != [line.split() for line in expected.splitlines()]:
            raise AssertionError(f"Disc {disc} cue sheet differs beyond the image filename or spacing")
        size = compare(original.with_suffix(".bin"), rebuilt)
        return f"Disc {disc}: {size:,} bytes identical, cue verified"


def main():
    check_rom.check()
    (ROOT / "work").mkdir(exist_ok=True)
    with ThreadPoolExecutor(len(build.DISCS)) as pool:
        for result in pool.map(verify, build.DISCS):
            print(result)


if __name__ == "__main__":
    main()
