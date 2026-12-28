# HEXAMOON.BIN and its compression

Same file on both discs.

## Index (verified: `tools/hexa_archive.py` fails unless the records tile the file exactly)
- Sectors 0-24 are the index: 7 u32 header, then 3585 records of 12 bytes (`id`, first sector, byte size),
  stored back to back from sector 25 to the end. The header is `0, 1471, 1567, 1568, 1830, 3577, 3585`:
  the first record of each of 6 sections, then the count. The game keeps it at `0x80085C78`.
- The game looks a file up by (section, id) (`0x8001CC88`). Ids repeat between sections.
- Unpacked names are `<record index>_<id>.bin`.

| Section | Records | Holds |
|---|---|---|
| 0 | 0-1470 | TIM images, compressed (verified); record 89 (id 0) is the font |
| 1 | 1471-1566 | code overlays with their text (verified: text.md) |
| 2 | 1567 | one small file |
| 3-5 | 1568-3584 | battle maps, models, sound (guess: no Japanese found by the scan) |

## "ike" LZ (verified)
Magic `9D 89 69 6B 65 00`, unpacked size u16 at 0x0B, stream from 0x0D. Decompressor at `0x8001B724`; the loader
calls it at `0x8001CE18` when bytes 2-4 are `ike`. `tools/ike.py` is the port: it matched the game's own routine
run under unicorn on every tenth compressed file (147 of 1470, 0 mismatches, sizes match the header).
Phase 5 added `ike.compress(data, original)`. Round trips pass for synthetic flag, distance and length
boundaries and real TIMs 1, 5 and 10. It updates the compressed payload length at 6 and the raw size at
0x0B. Header bytes 8..10 are preserved and their meaning is unknown. Recompression can exceed the original
sector count. The marker build changes only uncompressed records. Check the game's loader with a recompressed
TIM before shipping graphics changes.
