# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract, not started. Last build: both unedited discs (2026-12-28 19:59 Sydney), SHA-1s match `rom.sha1`. Both booted to the title menu (`work/qa/identity_smoke1` and `work/qa/identity_smoke2`).
- **Done:** Phase 0 (setup). Phase 1 (recon, `tools/recon_check.py`): see `docs/re/` (archive and compression, text and overlays, control codes, font, graphics survey). No earlier fan patch or official English names found beyond the title logo. Phase 2 (debug tool, `tools/debug_check.py`): every scene, menu and battle overlay with dialogue by warp, plus a string viewer (`docs/re/debug.md`).
  - Phase 3 (identity build): `python -X utf8 tools/identity_check.py` freshly unpacked and repacked both discs in temporary folders. Both BINs matched byte for byte and both cue sheets matched after accounting for filenames and spacing. Keep the unedited unpack/pack path available as translation stages are added.
- **Next:** extract the text to `script/`, prove that each decoded string re-encodes to the original bytes and account for all text ranges. Set the phase 4 check to the roundtrip and coverage test.
  - Helpers: `tools/hexa_archive.py OUTDIR` (unpacks to `work/unpacked`), `tools/tim.py`, `tools/gfx_survey.py`, `tools/movie_sheets.py`.
  - Phase 4: overlay id 2004 (record 1493, 234 strings) is not in the scene table at `0x8006A994`, so the warp can't reach it; check whether it is dead data.
- **Debug tool limits:** the ending past 9010's final battle and the credits are movies, not reached by warp.
- **Later, known gaps:** control codes `C ! % ^ * ; # E` undecoded (phase 4); no compressor yet (needed for edited files); movie speech not surveyed (phase 6); font has no `j`/`q`, so English needs new glyphs and a VWF hook at `0x8002D7C4` (phase 5).
- **Open bugs:** none.
- **Waiting on the user:** nothing.
