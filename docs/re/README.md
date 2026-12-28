# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| `archive.md` | `HEXAMOON.BIN` index and the "ike" compression | verified |
| `text.md` | text locations, overlays and pointers, control codes, font, drawing | argument lengths verified by disassembly, some effects still inferred |
| `extraction.md` | JSON fields, coverage, embedded labels, reference sites, obsolete overlay 2004 | verified by roundtrip against both discs |
| `graphics.md` | text drawn as an image or in a movie, pictures inside records too | every row redrawn or kept with a reason |
| `insert.md` | the English build: packing, placement, pictures and how nested ones are written | text and battle interface verified on screen |
| `movies.tsv` | every movie: discs, speech, spoken lines, where scenes play it (`tools/movies.py`) | places verified in code; speech by two speech models |
| `debug.md` | scene warp, string viewer and the phase 8 screenshot runs: how the game picks a scene, what the warp can't reach | verified |
| `speakers.md` | who says each line, which lines share a window, name plates | verified, 610 lines unknown |
| `marker.md` | English encoding, font, relocation, proof shots and box limits | verified by the phase 5 marker check |

`tools/recon_check.py` checks the main claims against the disc.
