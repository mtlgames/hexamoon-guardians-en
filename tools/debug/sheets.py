"""Contact sheets of the scene proof shots, 32 per sheet: python -X utf8 tools/debug/sheets.py [STATES_DIR] [OUT_PREFIX]"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

W, H = 256, 192


def main(src="work/states/scenes", out="work/qa/scenes"):
    shots = sorted(Path(src).glob("*.png"))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    for part in range(0, len(shots), 32):
        sheet = Image.new("RGB", (W * 4, H * 8), (60, 0, 60))
        for k, path in enumerate(shots[part:part + 32]):
            at = ((k % 4) * W, (k // 4) * H)
            sheet.paste(Image.open(path).convert("RGB").resize((W, H)), at)
            ImageDraw.Draw(sheet).text((at[0] + 4, at[1] + 4), path.stem, fill=(255, 255, 0))
        sheet.save(f"{out}{part // 32}.png")
    print(len(shots), "shots")


if __name__ == "__main__":
    main(*sys.argv[1:])
