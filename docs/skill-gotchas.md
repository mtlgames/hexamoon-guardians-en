# Skill gotchas

- platform-ps1.md: ffprobe gives no duration for a `str2352.py`-converted STR (`N/A`); use size / 2352 / 150 seconds.
- emulator-qa.md / lua/pcsx_lib.lua: under `--debugger` PCSX-Redux can pause with `ev.exception` false (no breakpoint of ours at the pc); the driver ignores it and the run sits idle until the timeout (reads as "starved, 4 s of CPU"). Resume from an `ExecutionFlow::Pause` listener through `PCSX.nextTick` (calling `resumeEmulator()` directly in the listener does not help).
- emulator-qa.md: an exec hook on a loader's first instruction did not fire on later passes of the loop (the code re-enters below it); hook the instruction that reads the id.
- assets/warp.lua.template: scripts chain to the next scene before the run ends; latch SCENE_OK and `L.stop()` some frames later, or the flag reads as not set and the state is of the next scene.
- assets (visual-qa agent): the plugin's `visual-qa` agent looks for `docs/visual-qa-brief.md`, which the template repo does not have until phase 8.
- platform-ps1.md: a branch delay slot can load the high half of a string pointer hundreds of instructions before a shared ADDIU. Record all incoming LUI sites before relocating.
- pipeline.md (Extract): alignment bytes after the first NUL can contain stale nonzero data. Debug records can also put labels at odd offsets (+9 in a 44-byte record here).
- pipeline.md (Width gate): prefix TSV headers with # for boxes.py. Plain column names count as another text group.
- platform-ps1.md: the same renderer uses different widths for the swap-disc and card prompts. Log window dimensions at the parser and check the rightmost ink.
- translation.md (Review): codex writes findings in many layouts. Give the exact one-line form in the brief (`id` - why - `id`: `New English`), so a parser can turn the report into a `batches.py fix` file; loose wording cost half the first reports.
- translation.md (Review): each codex review needs about 0.4 GB; six at once beside a speech model ran a 16 GB PC out of memory and left an empty report file. Treat a 0-byte report as missing.
- translation.md (Voiced FMV): faster-whisper with a current PyAV fails on its own file reader; pass it a numpy array read with `wave`. large-v3 ran out of memory, large-v3-turbo and kotoba-whisper fit. A 30 s window drops lines after a silence (use overlapping 10 s pieces), and an initial prompt of names makes the model print those names in silence: confirm on short crops without a prompt.
- batches.py: a glossary row for a word that starts with an honorific's kana (ヘキサムーンくんだり) must be cut to name + honorific (ヘキサムーンくん) to switch that rule off.
- graphics.md (Parallel redraws): archives hold byte-identical copies of a picture under other ids; write each redraw under every copy's name (7 of 72 here).
- translation.md (Review): `qa_gate.py` only proves a verdict exists. Nothing in it ties a `fixed` verdict to the findings, so about a dozen that deserved a fix were passed over here with nothing on record; keep a ledger with the corrected line or the reason per finding, and compare it with the script.
- translation.md (Voiced FMV): movie subtitles live outside the script files, so `batches.py chapters` leaves them out of the story pass unless `story()` adds them; find the scenes from the code that calls the movie player.
- translation.md (Voiced FMV): two faster-whisper models loaded one after the other in one process died without a message; use one process per model.
- platform-ps1.md: check references even to long zero runs in the EXE. The 4 KiB candidate here has three live addresses at its start.
