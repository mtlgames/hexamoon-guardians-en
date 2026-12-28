# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translation, not started. Last build was the phase 5 marker pair (2026-12-28 20:40:58 Sydney). Both passed cold-boot smoke in `work/qa/marker/smoke1` and `smoke2`. BIN SHA-1 disc 1 `b475d8a46389ec2d2e14e5b46e8f5df425de2c75`, disc 2 `9a4b6b32c2dabdb47ceb6ea6ae0852a56af3e435`.
- **Done:** Phase 0 (setup). Phase 1 (recon, `tools/recon_check.py`): see `docs/re/` (archive and compression, text and overlays, control codes, font, graphics survey). No earlier fan patch or official English names found beyond the title logo. Phase 2 (debug tool, `tools/debug_check.py`): every scene, menu and battle overlay with dialogue by warp, plus a string viewer (`docs/re/debug.md`).
  - Phase 3 (identity build): `python -X utf8 tools/identity_check.py` freshly unpacked and repacked both discs in temporary folders. Both BINs matched byte for byte and both cue sheets matched after accounting for filenames and spacing. Keep the unedited unpack/pack path available as translation stages are added.
  - Phase 4 (extract): `python -X utf8 tools/extract_check.py` passed on fresh reads of both originals. 18,346 entries in 92 JSON files, 399 marked data including the obsolete script 2004. See `docs/re/extraction.md` for fields, coverage and limitations. Control lengths in `docs/re/text.md`.
  - Phase 5 (engine spike): `python -X utf8 tools/marker_check.py` passed. Both raw payloads verified. 17,947 markers, 449 relocations, 13 groups, printable ASCII including double spaces. `docs/re/marker.md` covers the VWF and limits. Shots in `work/qa/shots/markers`. The BIOS title is previewed in-game, hidden test screens sampled. No full branch or graphics coverage yet.
- **Next:** phase 6. Prepare translation batches, glossary and reviewer passes using the skill. Survey speech, handle subtitles and redraw the graphics in `docs/re/graphics.md`. Use `marker.group(row)`, `docs/boxes.tsv` and `latin.width` for the real groups and pixel limits. Keep the JSON ids and command tokens. The marker build uses a pangram dictionary for stress, so check actual English storage independently.
  - Helpers: `tools/hexa_archive.py OUTDIR` (unpacks to `work/unpacked`), `tools/tim.py`, `tools/gfx_survey.py`, `tools/movie_sheets.py`.
  - Preserve the identity path. Avoid the referenced zero run at EXE 5C280. The marker build never grows overlays. Check fixed records, ten occupied save slots, option highlights and numeric/text variables in the translated build. Use matching viewer banks and relocated addresses.
- **Debug tool limits:** the ending past 9010's final battle and the credits are movies, not reached by warp.
- **Later, known gaps:** `ike.compress` round trips but has not been tested in the game with edited TIMs. Check sector budgets and boot the redrawn graphics. Name plates remain Japanese graphics in the marker build.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
