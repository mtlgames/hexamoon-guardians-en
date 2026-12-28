# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check: not started. No English game build exists yet; the last build is the phase 5 marker pair (BIN SHA-1 disc 1 `b475d8a46389ec2d2e14e5b46e8f5df425de2c75`, disc 2 `9a4b6b32c2dabdb47ceb6ea6ae0852a56af3e435`).
- **Done:**
  - Phases 0 to 5: setup, recon (`docs/re/`), debug tool (`docs/re/debug.md`), identity build, extract (`docs/re/extraction.md`), engine spike and marker build (`docs/re/marker.md`). Their checks are in `docs/status.json`.
  - Phase 6 (translate), check `python -X utf8 tools/phase6_check.py`. All 18,346 entries: 17,947 in English, 399 marked data. Reviewed by codex once per batch (83) and twice per chapter in story order (33): two rounds are the limit (D16). What became of each of the 350 Critical and Important findings is in `docs/review/findings.tsv`: 322 fixed, 28 dismissed with a reason (D17). `tools/copies.py` lists repeated lines that drifted apart: run it after every text fix. 72 pictures redrawn, 6 kept (`docs/decisions.md` D11). 60 movie subtitle lines in the 21 voiced movies of 61 (`script/movies.tsv`, `docs/re/movies.tsv`), reviewed inside their chapters.
  - The harness's review of phase 6 failed it twice (2026-12-28). Every Critical and Important finding of both rounds is fixed; the last one was the welcome boards (rows 268, 273), which now read MUSE & DIANA-SAMA. Two Minors are open in `docs/polish.md`, due in phase 7: branch labels in the story files, and a check for picture changes outside the lettering.
- **After any text change** (phase 7 and 8 fits and fixes too) the phase 6 check fails until the change is recorded: `python -X utf8 tools/review.py changes` (codex reads only the changed lines, in context), then `tools/findings.py draft`, settle any `open` row, then `tools/findings.py record` (add a reason in quotes for wording changed after that review).
- **Next:** phase 7, the English build.
  - Text: insert `script/*.json` the way the marker build does (`tools/marker.py`), with the real English. Check its storage on its own: the marker's dictionary was a pangram. `latin.encode` does not handle ♪ ○ × △ □ yet; the original glyphs survive the font change.
  - Pictures: `python -X utf8 tools/gfx.py GROUP` for each `gfx/*.json` and `tools/gfx_plates.py` write `build/gfx/*.bin`, each the size of the original file, identical copies included. Import them into the archive. `ike.compress` round trips but has never run in the game: check sector budgets and boot them.
  - Movies: put `script/movies.tsv` on screen, by re-encoding those 21 movies at their original size or by drawing over them at run time. Not decided; try the re-encode's quality first. Two rows are "likely", with the evidence beside them. Times come from speech recognition: check the sync on screen.
  - Keep the identity path. Avoid the referenced zero run at EXE 5C280. Check fixed records, ten occupied save slots, option highlights and number/text variables. Use matching viewer banks and relocated addresses.
- **Look at on screen (phase 8):** lines whose context the script alone does not settle.
  - 1528_5020_000E8, 1558_8020_039A4, 1558_8020_00D00, 1554_8010_004EC, 1554_8010_015EC, 1554_8010_038B0: who speaks, or to whom.
  - 1526_5015_000FC: `{space}` in mid-sentence. 1555_30102: arrow symbols in the menu.
  - 1484_20000_00150, 00174, 0021C: menu columns line up. 1492_30101 and 1480_30001 are test menus with 2 to 12 byte fields, so their words are clipped (D14).
  - Rows the original code puts in the wrong person's window (`docs/re/speakers.tsv`): 1497_2030_035CC is Daichi's line under Iwama's plate, 1506_3010_000D8 and 00104 are Mutsumi's under Daichi's, 1513_3071_00758 is Diana's under Muse's, exe_04270 and 04284 are Muse's under Lune's. The English follows the true speaker. If the wrong plate shows on screen, patch the name call or reword the row to suit the plate.
  - Rows shared by several branches must read right in each: 1505_3000_00AA4, 1506_3010_000C4.
- **Debug tool limits:** the ending past 9010's final battle and the credits are movies, not reached by warp.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Good to know: the spellings De-Rinja, Ka-Vine, Va-Luga and Leodegrance Greisen are guesses from the kana (no official English found); a change is one glossary row and a search.
