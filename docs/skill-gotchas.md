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
- platform-ps1.md: check references even to long zero runs in the EXE. The 4 KiB candidate here has three live addresses at its start.
