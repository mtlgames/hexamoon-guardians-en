# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator: done (`python -X utf8 tools/phase8_check.py` passes). Phase 9 not started.
- **Done:**
  - Phases 0 to 5: setup, recon (`docs/re/`), debug tool (`docs/re/debug.md`), identity build, extract (`docs/re/extraction.md`), engine spike and marker build (`docs/re/marker.md`). Their checks are in `docs/status.json`.
  - Phase 6 (translate). All 18,346 entries: 17,947 in English, 399 marked data. Reviewed by codex once per batch and twice per chapter (D16); findings in `docs/review/findings.tsv`. `tools/copies.py` lists repeated lines that drifted apart: run it after every text fix.
  - Phase 7 (insert, fit, check): English discs with all text, the redrawn pictures and subtitles painted over the voiced movies (`docs/re/insert.md`). `tools/gate.py` verifies pointers, pictures, writes and leftover Japanese.
  - Phase 8 (QA): the runners of `docs/re/debug.md` §Phase 8 runners show every string, scene, battle, movie, menu and the credits; codex judged every sheet (`docs/visual-qa-brief.md` holds the standing non-bugs). Fixed on the way: two wrong name plates of the original (D24), ON and OFF off their highlights in the options, "Lost Guardians" in chapter 4, three pictures the survey had missed (233, 355, 1036).
- **After any text change** (`script/`, `movies.tsv` too) the phase 6 check fails until the change is recorded: `python -X utf8 tools/batches.py chapters`, `tools/review.py changes` (codex reads only the changed lines), `tools/findings.py draft`, settle any `open` row, `tools/findings.py record`.
- **After any change to the build** the phase 8 sheets are out of date: `build.py`, then `tools/menus.py`, `movie_tour.py`, `view.py`, `tour.py` (about an hour together; unchanged ones are skipped), `qa_init.py`, and codex on what `qa_gate.py todo` lists.
- **Next:** phase 9: `tools/release.py` from the skill's `assets/release.py`, agent playtests of every chapter on the release candidate, 4 page screenshots in `docs/screenshots/`, README with the base hashes. It ends at a built and verified zip; never publish.
- **Known limits:**
  - The width lint ignores `{space}`, variable values and the options padding; the viewer shows those rows on screen instead.
  - `tour.lua` takes one path through the choices; the lines of the others were seen in the viewer only, not in their scene.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Good to know:
  - The spellings De-Rinja, Ka-Vine, Va-Luga and Leodegrance Greisen are guesses from the kana (no official English found); a change is one glossary row and a search.
  - Ending credits (`gfx/credits.txt`): no official English credits were found, so staff names are Hepburn readings of the kanji and some are likely wrong (D20). If you know a reading, it is one line in that file.
