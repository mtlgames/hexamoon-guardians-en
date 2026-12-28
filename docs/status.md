# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool, not started. Last build: unedited rebuild of both discs (2026-12-28), byte-identical to the dumps.
- **Done:** Phase 0 (setup). Phase 1 (recon, `tools/recon_check.py`): see `docs/re/` (archive and compression, text and overlays, control codes, font, graphics survey). No earlier fan patch or official English names found beyond the title logo.
- **Next:** debug tool. Leads:
  - Story scripts are overlays loaded at `0x800DE480` (`docs/re/text.md`), one per chapter part, ids 1010-9010; a warp can force the id the loader reads (`0x8001CC88` = load by section, id).
  - Cold boot to the first scene: `tools/routes/boot.txt`, then Up, Circle (the title cursor starts on CONTINUE). Mashing Circle plays through the dialogue.
  - `tools/tim.py`, `tools/hexa_archive.py OUTDIR` (unpacks to `work/unpacked`), `tools/gfx_survey.py`, `tools/movie_sheets.py`.
- **Later, known gaps:** control codes `C ! % ^ * ; # E` undecoded (phase 4); no compressor yet (needed for edited files); movie speech not surveyed (phase 6); font has no `j`/`q`, so English needs new glyphs and a VWF hook at `0x8002D7C4` (phase 5).
- **Open bugs:** none.
- **Waiting on the user:** nothing.
