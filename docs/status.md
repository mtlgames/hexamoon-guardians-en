# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon, not started. Last build: unedited rebuild of both discs (2026-12-28), byte-identical to the dumps.
- **Done:** Phase 0 (setup): emulator, BIOS and disc tools fetched; both originals pass `emu.py --selfcheck` and boot to the title menu (`tools/doctor_check.py`); `build.py` unpacks and repacks both discs. Input is proven by scripted pad presses only; the emulator window's keyboard input was not tried (unattended run).
- **Next:** recon. Known so far:
  - The program (`SLPS_026.41` = `SLPS_026.42`) and `HEXAMOON.BIN` (167,442,432 bytes) are the same on both discs. `HEXAMOON.XA` and the movies (`ADV/`, `BTL1/`, `BTL2/`, all `.STR`) differ by disc.
  - `HEXAMOON.BIN` starts with what looks like a table of 8-byte entries (two u32, the first rising like sector numbers): a guess, format unproven.
  - To do: the archive's index and compression, text encoding, pointers, control codes, fonts, free space, the graphics-text survey (also text and speech in the movies), earlier patches and official English names.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
