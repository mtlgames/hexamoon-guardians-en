# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator: not started. Phase 7 passed (`python -X utf8 tools/phase7_check.py`).
- **Done:**
  - Phases 0 to 5: setup, recon (`docs/re/`), debug tool (`docs/re/debug.md`), identity build, extract (`docs/re/extraction.md`), engine spike and marker build (`docs/re/marker.md`). Their checks are in `docs/status.json`.
  - Phase 6 (translate). All 18,346 entries: 17,947 in English, 399 marked data. Reviewed by codex once per batch and twice per chapter (D16); findings in `docs/review/findings.tsv`. `tools/copies.py` lists repeated lines that drifted apart: run it after every text fix.
  - Phase 7 (insert, fit, check): English discs with all text, the redrawn pictures (whole records and those inside records: battle interface, attack names, unit plates, ending credits) and subtitles painted over the voiced movies (`docs/re/insert.md`). The new picture wording had one codex review; its findings are fixed.
- **Phase 7 review** (failed once): its four Important findings are fixed: the build no longer needs `work/unpacked`,
  and `tools/gate.py` (in the pre-commit check and phase 7) verifies pointers, pictures, writes and leftover Japanese
  (`docs/re/insert.md` §Checks). Minor finding 2 (slow archive rebuild) is fixed. Minor finding 1 is open: the width
  lint ignores `{space}`, variable values and the options padding.
  Second review: both Important findings fixed (the list of picture copies is read only with its pinned digest; a
  missing box shot fails the gate).
- **After any text change** (`script/`, `movies.tsv` too) the phase 6 check fails until the change is recorded: `python -X utf8 tools/batches.py chapters`, `tools/review.py changes` (codex reads only the changed lines), `tools/findings.py draft`, settle any `open` row, `tools/findings.py record`.
- **Next** (phase 8):
  - Seen on screen so far: opening scene, choices, a battle (commands, stat panels, attack names, damage marks, a unit plate), recap, options, load prompt, save prompt, both discs' boot, movies 101, 0 and 1001 with subtitles.
  - Not yet seen: **the ending credits** (record 3579 was repacked; no warp reaches them, so a way to show them is needed), a movie played from inside a battle and the battle going on after it, subtitle sync in the other 18 voiced movies (`MOVIE=N`, `docs/re/debug.md`), ten occupied save slots, disc-swap and error screens, number variables, the card title, the dictionary on a full chapter.
  - `debug_check.py` now runs against the English build (`build/hexamoon_en_disc1.cue`), and its string viewer reads the Japanese banks: give it `--var "VIEWDIR='work/en'"` with addresses from `work/en/addresses.tsv`, or point it at the originals. Not rerun since phase 2.
- **Look at on screen (phase 8):** lines whose context the script alone does not settle.
  - 1528_5020_000E8, 1558_8020_039A4, 1558_8020_00D00, 1554_8010_004EC, 1554_8010_015EC, 1554_8010_038B0: who speaks, or to whom.
  - 1526_5015_000FC: `{space}` in mid-sentence. 1555_30102: arrow symbols in the menu.
  - 1484_20000_00150, 00174, 0021C: menu columns line up. 1492_30101 and 1480_30001 are test menus with 2 to 12 byte fields, so their words are clipped (D14).
  - Rows the original code puts in the wrong person's window (`docs/re/speakers.tsv`): 1497_2030_035CC is Daichi's line under Iwama's plate, 1506_3010_000D8 and 00104 are Mutsumi's under Daichi's, 1513_3071_00758 is Diana's under Muse's, exe_04270 and 04284 are Muse's under Lune's. The English follows the true speaker. If the wrong plate shows on screen, patch the name call or reword the row to suit the plate.
  - Rows shared by several branches must read right in each: 1505_3000_00AA4, 1506_3010_000C4.
- **Debug tool limits:** the ending past 9010's final battle and the credits are not reached by warp.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Good to know:
  - The spellings De-Rinja, Ka-Vine, Va-Luga and Leodegrance Greisen are guesses from the kana (no official English found); a change is one glossary row and a search.
  - Ending credits (`gfx/credits.txt`): no official English credits were found, so staff names are Hepburn readings of the kanji and some are likely wrong (D20). If you know a reading, it is one line in that file.
