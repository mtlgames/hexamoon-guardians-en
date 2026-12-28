# The English build (phase 7)

`python -X utf8 build.py` runs `tools/insert.py` (work/en/) and packs `build/hexamoon_en_disc{1,2}.cue`.
`build.py --marker` builds the phase 5 marker discs as `build/hexamoon_marker_disc*.cue`.

## Text (verified on screen: scene 1010, 2000 choices, 20100, 80000, options, load, save prompt)
- English is about 20% longer in bytes than the Japanese on nearly every overlay. It stays in the original pools:
  `tools/dictionary.py` packs it with 255 entries (`DF,n`), expanded by `tools/latin.asm` before the parser reads a
  string. Only the test programs set text variables (jal 8002E72C is only in 1480 and 1489), so story strings reach the
  screen through the parser alone.
- EXE RAM in the retired kanji-code table: widths 80011B00 (cells 128..228), code 80011C00 (.area 0x180), entry ends
  80011D80, entries 80011F80 (0x600 bytes), parse scratch 80012580..8001277C.
- ♪○×△□ are the game's own glyphs copied to cells 224..228 (one byte E0..E4).
- `insert.place`: a string that fits stays; others go into merged free slots (with unreferenced alignment padding)
  that keep the pointer's upper half; if that fails, the bank's movable strings are all packed again.
- Options row: ON and OFF are padded to the highlights (1 px off at most). Card title: `ＨＥＸＡＭＯＯＮ` (D18).

## Pictures
`insert.py` draws `gfx/*.json` and the plates again, then replaces the archive records (`ike.compress` where the record
was compressed; later records move). Big pictures: byte 5 of the header is the high byte of the packed length, and the
u16 at 0x0B is the low half of the unpacked size.

## Not done: pictures inside records (found 2026-12-28, `tools/gfx_nested.py`)
The phase 1 survey opened only whole records. Battle maps (sections 3 to 5) and record 3579 hold 8,185 more distinct
pictures as ike streams inside them. The battle name plate is Japanese on screen because each map carries its own copy
of image 88. Numbers below are `gfx_nested.py`'s (work/qa/gfx/nested/index.tsv and sheets).

| Pictures | What | Copies | Packed, original / ours |
|---|---|---|---|
| 30 | battle interface: commands, states, stat labels, two prompts | 15 | 12379 / 13003 |
| 31 | attack names (about 40) | 15 | 17080 / 17769 |
| 32 | unit name plates | 15 | 8497 / 8675 |
| 8146..8183 (320x240) | ending credits: cast, staff, special thanks (D3: English) | 1 | 8147: 19913 / 20644 |
| stand-ins | 丁稚 portraits with names and a mood, 4-bit pages | - | not traced to a scene |
| 0088 copies | name plates inside the battle maps (byte copies of record 88, so not listed by the tool) | 15 | not measured |

- Our packed stream is larger than the original, so writing in place fails. Either improve `ike.compress` (optimal
  parse; the original also uses the short two-byte match forms that ours never emits) until it fits the old length, or
  learn each container's offset table and move what follows.
- Portraits (4-bit 256x256, 996) and sprite frames (256x176, about 7,000, one in 48 viewed) hold no lettering apart
  from the stand-ins. The 214 "ui" pictures were all viewed; the rest are map tiles and sprites.
