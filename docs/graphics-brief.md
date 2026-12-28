# Graphics brief - Hexamoon Guardians (PlayStation)

You redraw Japanese text drawn as graphics in English for a fan patch. Work only on the groups named in your dispatch, one at a time.
Do all the drawing yourself; do not dispatch subagents.

## Read first
1. `work/gfx/<group>.txt` - your rows: survey number, file, what the Japanese says, the English to use, hints.
2. `python tools/gfx.py` - its docstring is the format of `gfx/<group>.json` - and the finished pilots `gfx/cards.json`, `gfx/titles.json`.
3. `glossary.md` for names; `docs/fonts.md`: only fonts in `fonts/`.
Originals are rendered in `work/gfx/jp/<row>.png`. Most images are 320x176 or 320x240 with a 256-colour palette. They are shown on a
TV-sized screen: letters under 8 pixels high can't be read.

## You may write only
`gfx/<group>.json`. Don't edit `tools/`, the build, `glossary.md` or another group's file; don't run an emulator; don't commit. If you need
a change to shared code, describe it in your report.

## How
- Measure on a zoomed crop first: `python -X utf8 "$(python tools/skill.py)/scripts/sheet.py" work/gfx/jp/0587.png --crop x,y,w,h --zoom 4 --out
  <scratch>.png` and read it.
- Clear only the lettering ("ink" with a dark/light limit inside a tight rect or poly; "from" to copy clean material), so that wood grain, cloth folds
  and shading stay. Then draw the English in the same colour, weight and slant, following the surface: use "quad" for perspective, "angle" for tilt.
- Text that a character or object covers in part: draw the English so that it reads naturally in the visible part, and list the covering
  shape in "under" so that the art in front stays untouched.
- The same sign in several images (day, dusk, night) gets the same English, size and place.
- Vertical signs: turn the English 90 degrees clockwise ("angle": -90), or stack short words, whichever reads better.

## Check every image
- `python -X utf8 tools/gfx.py --sheet <group>`, then read crops of `work/gfx/<group>.png` or `work/gfx/en/<row>.png` at zoom 3 or more: every letter
  readable, nothing left of the Japanese, no smears, the colours outside the text unchanged.

## Report (your final message)
Per group: rows done, rows not done and why, anything uncertain, shared-code changes you need.
