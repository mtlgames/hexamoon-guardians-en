# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build, not started. Last build: both unedited discs (2026-12-28 19:59 Sydney), SHA-1s match `rom.sha1`. Both booted to the title menu (`work/qa/identity_smoke1` and `work/qa/identity_smoke2`).
- **Done:** Phase 0 (setup). Phase 1 (recon, `tools/recon_check.py`): see `docs/re/` (archive and compression, text and overlays, control codes, font, graphics survey). No earlier fan patch or official English names found beyond the title logo. Phase 2 (debug tool, `tools/debug_check.py`): every scene, menu and battle overlay with dialogue by warp, plus a string viewer (`docs/re/debug.md`).
  - Phase 3 (identity build): `python -X utf8 tools/identity_check.py` freshly unpacked and repacked both discs in temporary folders. Both BINs matched byte for byte and both cue sheets matched after accounting for filenames and spacing. Keep the unedited unpack/pack path available as translation stages are added.
  - Phase 4 (extract): `python -X utf8 tools/extract_check.py` passed on fresh reads of both originals. 18,346 entries in 92 JSON files, 399 marked data including the obsolete script 2004. See `docs/re/extraction.md` for fields, coverage and limitations. Control lengths in `docs/re/text.md`.
- **Next:** phase 5. Implement the font/VWF and marker build, prove relocation and compression, then cold boot and measure each text group with proof shots for the skill's `boxes.py` gate. Keep the identity path. The largest unpacked overlay is 8020 (63,884 bytes), leaving only 0x21F4 to the next known buffer. Verify space in RAM first.
  - Helpers: `tools/hexa_archive.py OUTDIR` (unpacks to `work/unpacked`), `tools/tim.py`, `tools/gfx_survey.py`, `tools/movie_sheets.py`.
  - Shared LUI sites, embedded labels, the BIOS card title and two unreferenced labels need care. Preserve generated numeric glyphs at 0x8002DD58. Check diagnostic and debug groups with the viewer.
- **Debug tool limits:** the ending past 9010's final battle and the credits are movies, not reached by warp.
- **Later, known gaps:** no compressor yet (needed for edited files); movie speech not surveyed (phase 6); font has no `j`/`q`, so English needs new glyphs and a VWF hook at `0x8002D7C4` (phase 5).
- **Open bugs:** none.
- **Waiting on the user:** nothing.
