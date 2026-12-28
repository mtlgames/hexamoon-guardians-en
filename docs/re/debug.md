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

One string by hand: `--var "VIEW='2000:800DE4A4,9000:800DE4B0'"` shows those strings (overlay id : RAM address) in
turn, in the host scene's own dialogue box, one shot `view_<id>_<address>.png` each (`VIEWDIR='work/en'` with the
addresses of `work/en/addresses.tsv` for the English). All of them: `tools/view.py`, below.

Check of all of it: `python -X utf8 tools/debug_check.py` (regen of the whole list plus the viewer).

## Any movie from a cold boot
`--var "MOVIE=101"` without `SCENE` plays that movie in place of the intro's two, with a shot every `SHOTN` frames for
`SHOTFOR` (`movie_NNNNN.png`). Disc 2 movies need the disc 2 cue.

## Phase 8 runners (all write their sheets under `work/qa/tour/`, their logs under `work/qa/cover/`)
| Runner | What it shows |
|---|---|
| `tools/view.py` | every string of the build in the game's own window, with its rows' neighbours and plate: `view/<bank>_sNN`, 22 windows each; `view/index.tsv` gives a window's ids. Lua: `view.lua` |
| `tools/tour.py [--jp]` | the story played from scene to scene, and every battle twice: `_won` steps through its events and goes on into the ending scenes, `_play` fights with random keys. One tile per new picture. `credits` is scene 25000. Lua: `tour.lua` |
| `tools/movie_tour.py` | two shots of every subtitle: `movies/<movie>`. Lua: `movie.lua` |
| `tools/menus.py [--jp]` | title, options, save, load, ten full slots, disc change, a lost battle, test menus: `menus/<case>_sNN`. Lua: `saves.lua`, `tour.lua` |
| `tools/qa_init.py` | registers the sheets for `qa_gate.py`, after any of the above |

What they rely on:
- A window is complete when the script calls `80048D14` (on a battle map `80031470`), which waits for circle.
- A battle script calls the player's phase `800478F8` and the enemies' `80045E78` until one returns non-zero; the reason
  is the u16 at `8007B04A`. 1 is won, other numbers are events of that battle, a number it does not know is the red
  `ttBetBattleNN` error screen. 21300 fights on while the byte `8007B8AE` is set.
- Units on a battle map: 32 slots of 32 bytes from `800736A0`, side at +2, hit points at +0x14.
- The save menu is `800206E4(next scene, part)`; a card's directory is at `*(gp+0x64) + 0x200`, twelve bytes a slot:
  u32 frames played, u32 next scene, two u16.
- The disc prompt is `8001D260(disc)`. After its lid was open the emulated drive fails every read, with the original
  discs too, so `saves.lua` changes the image with the lid shut and answers the drive's status checks itself; the search
  for the other disc's file and all reads after it are real.
- Disc 2 asks for disc 1 at NEW GAME. `DISC2=1` of `warp.lua` skips that prompt, so later scenes play from their own
  disc: on disc 1 a missing movie stops the scene.

## Not in the scene list
| Ids | Why |
|---|---|
| 5011, 5013, 6011-6016, 7001-7006 | stubs holding only test strings; they jump straight to 5010, 6010 or 7000 |
| 1200, 8999, 20000, 20800, 21400, 21700, 22000, 22100 | no dialogue (empty, debug-print or test-map stubs) |
| 2, 3, 1, 30000-30102 | programmers' test programs (`tools/menus.py` shows them) |

## Limits
- `tour.lua` presses circle after 150 frames (60 in `_won` runs) without a window. When that lands on the frame a line is
  ready, the line is dismissed and its shot is empty (5010 n0209, 4010 n0017, 4040's "...Lune?"): stop the keys there and
  look again before calling it a lost line.
- Warps start with the story's variables unset. `tour.lua` follows one path through the choices; the other lines are seen
  in the viewer.
- The save menu is the `save` scene (end of episode 1, through `0x800206E4`); `load` is the title's CONTINUE with
  an empty card.

No save editor: every scene is reached by warp. Saves hold progress only (no user-entered names), so phase 8's
menu checks use the warps.
