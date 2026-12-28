# Text, pointers, control codes, font

## Encoding (verified: the on-screen line found as cp932 bytes in RAM)
Shift-JIS (cp932), NUL-terminated, strings 4-byte aligned. ASCII bytes are control codes.

## Where the text is
| Place | What | State |
|---|---|---|
| Section 1 of the archive, ids 1010-9010 (records 1471-1566) | story scripts, one overlay per chapter part (`ＴＡＬＫ…`) | verified |
| 1473 (id 10000), 1475 (10001) | battle system: unit names, attacks, battle talk (about 520 and 170 strings) | verified they hold referenced text |
| 1550 (id 80000) | narration / recap, about 240 strings | verified referenced |
| 1480 (id 30001), 1489 (id 3) | test programs (battle map, XA, font tests) | guess: unreachable debug code |
| `SLPS_026.41` | memory card and disc messages, about 260 strings (many are internal debug names) | guess which are shown |

About 220,000 referenced characters in the overlays, about 15,600 distinct strings (counted with a loose filter;
phase 4 gives the exact figure).

## Pointers (verified)
Every overlay in section 1 loads at `0x800DE480` (18,228 of 18,228 bytes of script 1010 equal in RAM; the same
base wins the pointer vote in 84 files; 24 files have no text to vote with). Layout: u32, name, strings, then
MIPS code. Code reaches strings with `lui`/`addiu` pairs: 189 pairs for 179 of 181 runs in script 1010, all
517 strings of 1473 referenced. 1474 (id 30000) also has 8 pointer words. Moving a string means patching both
halves of each pair.

Free space (guess, prove in phase 5): the largest overlay (55,724 bytes) ends at `0x800EBE2C`; the next buffer
seen is `0x800F0000` (font load at start-up) and `0x8011C000` (unpack buffer). The EXE has zero runs of 4 KB at
file `0x5C27D` and 2 KB at `0x7B`.

## Control codes (parser verified by disassembly: jump table at `0x80012800`, loop from `0x8002E19C`)
| Code | Arguments | Meaning |
|---|---|---|
| `@` | - | new line (verified on screen text) |
| `R` `G` `B` | 2 hex | text colour (guess from the handlers and `R80…R00` around names) |
| `N` `T` | decimal (`N01T1…`) | speaker / voice selection of battle lines (guess) |
| `H` | decimal | number insertion (guess, `第H2回目`) |
| `C` `!` `%` `^` `*` `;` `#` `E` `e` | see `0x8002E220`-`0x8002E5B8` | not decoded yet; phase 4 must give each its argument length |

Every other byte in `0x20`-`0x65` falls to the default case; bytes of 0x66 and up are outside the table. Numeric
arguments are read by `0x8002D874` (decimal and hex forms).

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
