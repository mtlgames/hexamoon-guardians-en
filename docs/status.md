# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release 1.0 built and verified locally on 2026-12-29. Unpublished (D9).
- **Done:**
  - Phases 0 to 5: setup, recon (`docs/re/`), debug tool (`docs/re/debug.md`), identity build, extract (`docs/re/extraction.md`), engine spike and marker build (`docs/re/marker.md`). Their checks are in `docs/status.json`.
  - Phase 6 (translate). All 18,346 entries: 17,947 in English, 399 marked data. Reviewed by codex once per batch and twice per chapter (D16); findings in `docs/review/findings.tsv`. `tools/copies.py` lists repeated lines that drifted apart: run it after every text fix.
  - Phase 7 (insert, fit, check): English discs with all text, the redrawn pictures and subtitles painted over the voiced movies (`docs/re/insert.md`). `tools/gate.py` verifies pointers, pictures, writes and leftover Japanese.
  - Phase 8 (QA): the runners of `docs/re/debug.md` §Phase 8 runners show every string, scene, battle, movie, menu and the credits; codex judged every sheet (`docs/visual-qa-brief.md` holds the standing non-bugs). Fixed on the way: two wrong name plates of the original (D24), ON and OFF off their highlights in the options, "Lost Guardians" in chapter 4, three pictures the survey had missed (233, 355, 1036).
  - Phase 9 (release). `python -X utf8 tools/release.py --version 1.0 --force` passed. Both discs booted, all 17,946 tracked strings were shown, 1,094 visual sheets and 33 story reviews passed, and no scenes needed another tour. The ten episode samples and battle test found no issues (`docs/bugs.md`). Four project images are in `docs/screenshots/`.
  - `release/Hexamoon_Guardians_EN_v1.0.zip` contains two audited xdelta patches and the guide. The guide's commands reproduced both BINs exactly and its CUEs match the build. Patched SHA-1 values are `4617ef3ed692c225c75e4e017bf6049a9f72386d` and `739f23d647315e059f546b52127425a07e5c74af` in disc order.
- **After any text change** (`script/`, `movies.tsv` too) the phase 6 check fails until the change is recorded: `python -X utf8 tools/batches.py chapters`, `tools/review.py changes` (codex reads only the changed lines), `tools/findings.py draft`, settle any `open` row, `tools/findings.py record`.
- **After any change to the build** the phase 8 sheets are out of date: `build.py`, then `tools/menus.py`, `movie_tour.py`, `view.py`, `tour.py` (about an hour together; unchanged ones are skipped), `qa_init.py`, and codex on what `qa_gate.py todo` lists.
- **Next:** no outstanding phase. Keep the ZIP local. On a changed build repeat the affected tours and get fresh playtest reports before packaging again.
- **Known limits:**
  - The width lint ignores `{space}`, variable values and the options padding; the viewer shows those rows on screen instead.
  - `tour.lua` takes one path through the choices; the lines of the others were seen in the viewer only, not in their scene.
  - PCSX-Redux qa-3 needed simulated lid status for the disc swap, even with the originals (`docs/re/debug.md`). Hardware and a continuous playthrough remain untested.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Good to know:
  - The spellings De-Rinja, Ka-Vine, Va-Luga and Leodegrance Greisen are guesses from the kana (no official English found); a change is one glossary row and a search.
  - Ending credits (`gfx/credits.txt`): no official English credits were found, so staff names are Hepburn readings of the kanji and some are likely wrong (D20). If you know a reading, it is one line in that file.
