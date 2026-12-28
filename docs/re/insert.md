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

## Movie subtitles (`tools/subtitles.py`, `tools/subtitles.asm`)
The movies are 320x240, 15 fps, decoded to 24-bit, so the game cannot draw text over them and the subtitles are painted
into the pixels. `subtitles.py` draws each line of `script/movies.tsv` as a 2-bit bitmap at build time.
- The player is `0x80047D48(a0 = movie number)`, called from `0x80048498`. It decodes each frame in slices of 16 pixels
  and uploads each with `LoadImage` (`0x80048108`), from buffers at `80120000` and `80128000` (11,520 bytes each).
- A 128-byte stub in the retired glyph table reads the module (one sector, after the archive's last record) to
  `80123000`; the module reads the movie's lines to `80123800` (up to nine sectors). Both sit between the two buffers.
  The only address the code builds in that range is a byte of the temporary unpack buffer at `8011C000`.
- `0x80048164` also records the frame number of the sector header; the blit shows the cue that holds it.
- Seen on screen: movies 101, 0 and 1001, sync good to the eye. Not yet seen: a movie inside a battle.

## Checks
`tools/phase7_check.py` rebuilds and then compares: both built discs differ from the originals in the program and
`HEXAMOON.BIN` only; the program only in text slots, their pointers and the listed hooks; the archive only in text
overlays, the font, redrawn pictures and the appended subtitles.

## Pictures inside records (`tools/gfx_nested.py`, rows in `graphics.md`)
Battle maps (sections 3 to 5) and record 3579 hold 8,185 more distinct pictures as ike streams inside them.
`insert.pictures` writes every redrawn picture, a whole record or a nested one, over each stream that holds a copy of
its original (15 battle maps carry the interface and their own copy of the name plates, record 88).
- A stream must fit where the original was. The fast parse (`ike.greedy`) is 5% larger than the game's packer; where it
  does not fit, `ike.parse` (fewest bits, with the two-byte forms) is 6% smaller than the original. It takes about a
  second a picture and is cached in work/nested/packed.
- The credits redraw is larger than the Japanese on four cards. Record 3579 is an index of (number, offset) pairs and
  then the cards, 4-byte aligned; `insert.repack` lays them out again inside the record's old length. No card offset is
  hardcoded in the program or an overlay. **Not yet seen on screen** (phase 8).
- Portraits (256x256, 996) and sprite frames (256x176, about 7,000, one in 48 viewed) hold no lettering apart from nine
  developers' stand-ins (D19). The 214 other pictures were all viewed; the rest are map tiles and sprites.
- Seen on screen (scene 1100's battle): attack names, unit plate, damage marks, command menu, stat panels.
