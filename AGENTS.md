# Hexamoon Guardians (PS1, 2 discs) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json); `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work. `"$(python tools/skill.py)"` works in bash and PowerShell; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Build:    `python -X utf8 build.py`        -> build/hexamoon_en_disc1.cue, build/hexamoon_en_disc2.cue (checks the dumps against `rom.sha1` first)
- Check:    `python -X utf8 tools/check.py`  (dump hashes + tests + lint; the pre-commit hook runs this; needs `pip install pytest`)
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/hexamoon_en_disc1.cue --out work/qa/smoke --route tools/routes/boot.txt --smoke` (and disc 2; the originals: `python -X utf8 tools/doctor_check.py`)
- Debug:    `python -X utf8 tools/debug_check.py` (warp to every scene, string viewer; `--fresh` redoes all; one scene: `docs/re/debug.md`)
- QA:       `python -X utf8 tools/phase8_check.py` (gate); the screenshots it judges: `tools/view.py`, `tour.py`, `movie_tour.py`, `menus.py`, then `qa_init.py` (`docs/re/debug.md` §Phase 8 runners; an unchanged build reruns nothing)
- Release:  `python -X utf8 tools/release.py --version X.Y` (written in phase 9; patch + verify; never publish without the user)
- Clean:    `python -X utf8 "$(python tools/skill.py)/scripts/clean.py"` (published projects: lists rebuildable/downloadable files; `--yes` deletes)
- Fresh clone: `git config core.hooksPath tools/hooks`, then the skill's `scripts/fetch_emu.py` for each of `pcsx psx-bios mkpsxiso armips xdelta3`

## Paths
- Original discs: `rom/Hexamoon Guardians (Japan) (Disc 1|2).bin/.cue` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Unpacked, never edited: `work/disc1|2/tree` + `layout.xml`. Emulator: this repo's own copy in `tools/pcsx/` (PCSX-Redux QA fork qa-3; URL in its `SOURCE.txt`; gitignored). Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- `SLPS_026.41`/`SLPS_026.42` are the same program and `HEXAMOON.BIN` is the same file on both discs: one patched copy serves both. `HEXAMOON.XA` and the movie set differ.
- Run the two discs' builds, hashes and boots side by side; the emulator slots are shared with other projects, so don't raise `EMU_SLOTS`.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
