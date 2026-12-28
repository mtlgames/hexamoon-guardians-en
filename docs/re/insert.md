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
- Seen on screen: every subtitle (`tools/movie_tour.py`), and movies played inside a battle with the battle going on
  after them (`tools/tour.py`). The garbled first frame of a movie is the original's: it is shown before the mode switch.

## Corrected name plates (`insert.PLATES`)
Two scenes of the original call the wrong name routine; `insert.plate_writes` changes the call and `tools/gate.py` checks
it. The other rows under a doubtful plate (`speakers.tsv`: 1497_2030_035CC, exe_04270, exe_04284) share their window with
another speaker's words in the original too, and stay.

## Checks
`tools/gate.py` is the gate of both the pre-commit check (`tools/check.py`) and `tools/phase7_check.py`:
- strict lint, the box export, no text in a `data` row. A missing box shot fails: in a clone, run
  `tools/marker_check.py` first to make `work/qa/shots/markers`;
- every pointer of the finished program and overlays followed, its string expanded with the built dictionary and
  compared with the English; a write log (`work/en/writes.tsv`) through `tools/romdiff.py`; the original instructions
  of each hook pinned (`gate.HOOKS`: add a hook there with its asm), no branch into one, no reader of a vacated address;
- each redrawn picture at every place (credits: each index entry followed), the patched font, all else original;
- leftover Japanese outside the verified English, run by run in `tools/leftover_known.tsv`.
It rebuilds `work/en` only when an input changed (`insert.inputs`): about 15 s, else about 90 s. `tools/jp_left.py`,
`boxes.py` and `romdiff.py` are copies of the skill's scripts. `phase7_check.py` adds `build.py`, phase 6, the polish
list, redraws inside their lettering, and both built discs unpacked against the originals.
Pictures are read from the archive itself (`gfx.source`), so a build needs no `work/unpacked`.

## Pictures inside records (`tools/gfx_nested.py`, rows in `graphics.md`)
Battle maps (sections 3 to 5) and record 3579 hold 8,185 more distinct pictures as ike streams inside them.
`insert.pictures` writes every redrawn picture, a whole record or a nested one, over each stream that holds a copy of
its original (15 battle maps carry the interface and their own copy of the name plates, record 88).
The list of copies (`work/nested/index.json`, minutes to make) is read only with the digest pinned as
`gfx_nested.INDEX_SHA`, else made from the dump again; change the digest only with a deliberate change of `derive()`.
- A stream must fit where the original was. The fast parse (`ike.greedy`) is 5% larger than the game's packer; where it
  does not fit, `ike.parse` (fewest bits, with the two-byte forms) is 6% smaller than the original. It takes about a
  second a picture and is cached in work/nested/packed.
- The credits redraw is larger than the Japanese on four cards. Record 3579 is an index of (number, offset) pairs and
  then the cards, 4-byte aligned; `insert.repack` lays them out again inside the record's old length. No card offset is
  hardcoded in the program or an overlay. Seen on screen, every card (`tools/tour.py credits`).
- Portraits (256x256, 996) and sprite frames (256x176, about 7,000, one in 48 viewed) hold no lettering apart from nine
  developers' stand-ins (D19). The 214 other pictures were all viewed; the rest are map tiles and sprites.
- Seen on screen (scene 1100's battle): attack names, unit plate, damage marks, command menu, stat panels.
