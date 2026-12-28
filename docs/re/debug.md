# Debug tool: scene warp and string viewer

`tools/debug/warp.lua` (run through `emu.py --debugger`), scene list `tools/debug/scenes.tsv`.

## How it works (verified: the scene regen below)
- The scene loader at `0x8001AE24` reads the scene id, a u32 at `gp+0x30` = `0x80073338` (`gp` = `0x80073308`),
  loads overlay (section 1, id) to `0x800DE480` and calls the entry listed for that id in the table at
  `0x8006A994` (u32 id, u32 entry; ends `FFFFFFFF`). Scripts move on by changing the id.
- The warp presses through the title to NEW GAME, then rewrites the id `1010` the loader is about to read
  (exec hook at `0x8001AE40`; the function's first instruction is not hit on later passes).
- All text goes through the parser `0x8002E19C(a0 = start, a1 = end)` (via `0x8002ED08(string)`), which the
  warp logs, and which the string viewer redirects.
- Some scripts need images or movies their parent loads (warped directly they show the `btCashChk` or
  `mov_vram` error screen): 2010 (from 2000), 3071 and 3080 (3070), 5012, 5014 and 5016 (5010), 6020 (6010),
  8010 (8000). The warp starts at the parent and mashes through to them (`NAMES`).
- `tools/debug/sheets.py` puts the proof shots on contact sheets. Look at them after changing the warp: an error
  screen can still count as reached if a line was drawn first.
- `tools/debug/trace_load.lua` logs loader calls and every parsed string.

## Use
    python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/hexamoon_en_disc1.cue --out work/qa/warp \
        --script tools/debug/warp.lua --var "SCENE='3000'" --var MASHN=90 --frames 8000 --debugger --sheet
Options are listed at the top of `warp.lua` (`AFTER`, `MASHN`, `HOLD`, `FILES`, `VIEW`, `VIEWDIR`).

String viewer: `--var "VIEW='2000:800DE4A4,9000:800DE4B0'"` shows those strings (overlay id : RAM address) in
turn, in the host scene's own dialogue box, one shot `view_<id>_<address>.png` each. Add `--var MASHN=200` to
page on (the shot is taken 150 frames after the line starts, so a shorter interval shoots the next line). Phase 4
gives each string an id; until then an id is overlay id : address.

Check of all of it: `python -X utf8 tools/debug_check.py` (regen of the whole list plus the viewer).

## Any movie from a cold boot
`--var "MOVIE=101"` without `SCENE` plays that movie in place of the intro's two, with a shot every `SHOTN` frames for
`SHOTFOR` (`movie_NNNNN.png`). Disc 2 movies need the disc 2 cue.

## Not in the scene list
| Ids | Why |
|---|---|
| 5011, 5013, 6011-6016, 7001-7006 | stubs holding only test strings; they jump straight to 5010, 6010 or 7000 |
| 1200, 8999, 20000, 20800, 21400, 21700, 22000, 22100 | no dialogue (empty, debug-print or test-map stubs) |
| 2, 3, 1, 30000-30102, 25000 | programmers' test programs |

## Limits
- The ending: `9010` runs up to the final battle's flame picture (about 320 lines) and mashing Circle does not get
  past it. The ending and credits after it are movies, checked as files (`tools/movie_sheets.py`), not by warp.
- A disc 2 cold boot asks for disc 1, so all warps run on disc 1. The archive and the program are the same on
  both discs; only the movies and `HEXAMOON.XA` differ.
- The save menu is the `save` scene (end of episode 1, through `0x800206E4`); `load` is the title's CONTINUE with
  an empty card.

No save editor: every scene is reached by warp. Saves hold progress only (no user-entered names), so phase 8's
menu checks use the warps.
