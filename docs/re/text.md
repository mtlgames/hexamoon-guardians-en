# Text, pointers, control codes, font

## Encoding (verified: the on-screen line found as cp932 bytes in RAM)
Shift-JIS (cp932), NUL-terminated, normally 4-byte aligned. The test menus also embed unaligned
labels within records. ASCII bytes are control codes. See [extraction.md](extraction.md).

## Where the text is
| Place | What | State |
|---|---|---|
| Section 1 of the archive, ids 1010-9010 (records 1471-1566) | story scripts, one overlay per chapter part (`ＴＡＬＫ…`) | verified |
| 1473 (id 10000), 1475 (10001) | battle system: unit names, attacks, battle talk (about 520 and 170 strings) | verified they hold referenced text |
| 1550 (id 80000) | narration / recap, 120 strings including the header | verified referenced |
| 1480 (id 30001), 1489 (id 3) | test programs (battle map, XA, font tests) | guess: unreachable debug code |
| `SLPS_026.41` | 329 strings including battle dialogue, options, memory card and disc messages, diagnostic labels and standalone commands | guess which are shown |

18,017 overlay strings by location including commands and unused data. The two discs share all of this text.

## Pointers (verified)
The scene loader uses `0x800DE480` (18,228 of 18,228 bytes of script 1010 equal in RAM). The unused
overlay 2004 was linked at `0x800BBE48`. Typical layout: u32, name, strings, then
MIPS code. Code reaches strings with `lui`/`addiu` pairs: 189 pairs for 179 of 181 runs in script 1010, all
517 strings of 1473 referenced. 1474 (id 30000) also has 8 pointer words. Moving a string means patching both
halves of each pair.

Free space (guess, prove in phase 5): the largest unpacked overlay (8020, 63,884 bytes) ends at `0x800EDE0C`; the next buffer
seen is `0x800F0000` (font load at start-up) and `0x8011C000` (unpack buffer). The EXE has zero runs of 4 KB at
file `0x5C27D` and 2 KB at `0x7B`.

## Control codes (parser verified by disassembly: jump table at `0x80012800`, loop from `0x8002E19C`)
| Code | Arguments | Meaning |
|---|---|---|
| `@` | - | new line (verified on screen text) |
| `R` `G` `B` | 2 hex each | colour bytes copied into the glyph record from gp+18C |
| `N` | 2 digits | name graphic by column and row, 99 clears it (E50C) |
| `T` | 1 digit | 0, 1 or 2 selects the mouth-animation slot at 80014CC8 (effect inferred) |
| `H` | decimal run | insert a number from the variable table via 8002DD58. Digits are built from 4F82 immediates, so the new font must support these too |
| `C` | decimal run | insert a text variable via 8002DB50 (36-byte records at 800C74E8) |
| `!` / `*` | 1 digit / none | set / zero gp+350, used to calculate the glyph timing byte |
| `%` | 1 raw byte then 1 digit | writes gp+183 and gp+184 |
| `^` | 2 digits | writes gp+186 |
| `;` | none | clear the last glyph's end-of-line bit after parsing (E6D4) |
| `#` | 2 raw bytes | advance past both (E220) |
| `E` `e` | 5 digits | call 8001AEC8 with the parsed value (same destination as 8001A1C0) |
| ASCII space | none | change the preceding glyph's byte 5 to 3 (E5D0), distinct from the full-width space glyph |

Every other byte in `0x20`-`0x65` falls to the default case. Bytes of 0x66 and up are outside the table.
Numeric arguments use `0x8002D874` (jump table at `0x800127E0`). The -1 path stops before the first
non-digit. The fixed counts fall through a chain of digit reads. RGB has its own hex loops.

## Font (verified: rendered)
- Record 89 (section 0, id 0): a 256x256 4bpp TIM used as four 1bpp planes, 21x21 cells of 12x12 each.
- Cell order is the character table in the EXE at `0x800119C0` (u16 Shift-JIS code values, sorted, ends `FFFF`;
  1,757 entries, from the full-width space to private icon codes `F041`-). Lookup: binary search at `0x8002D2D0`; unknown characters draw blank.
- Loaded at start-up to VRAM (960, 256) by `0x8002CFE4`.
- The set has no `ｊ` or `ｑ` and only full-width Latin, so English needs its own glyphs.

## Drawing (verified by disassembly, not yet by a hook)
One sprite per character (256 sprite slots), typed out over frames; the character step is at `0x8002D534`.
The pen advances a fixed 12 px (18 px in mode 3) at `0x8002D7C4`-`0x8002D800`: the hook point for a
variable-width font (per-glyph width instead of 12). Lines advance 12 px plus a spacing field.
Dialogue boxes show a name plate over a two-line area; box widths are measured in phase 5.
