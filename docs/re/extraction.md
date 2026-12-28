# Script extraction

Run `python -X utf8 tools/extract.py` after unpacking disc 1. It creates missing banks only.
Use `--out work/redump` for a comparison. `--force` discards translations in the destination.
The game table is built in memory by `extract.codec` from the EXE font map and the commands
found on disc, using the vendored `tools/tbl.py`. The extra kanji 碗 occurs only in 2004.

## Verification

`python -X utf8 tools/extract_check.py` checks the dump hashes and freshly unpacks both discs
in parallel into a temporary directory. It compares both copies of the program and archive.
It checks the JSON against the source bytes, including each NUL and the padding of embedded
labels. No dependency on the previous unpack, translated build or external skill.

| Source | Strings |
|---|---:|
| EXE | 329 |
| Section 1, 96 overlays, 91 with text | 18,017 |
| Total across 92 files | 18,346 |
| Standalone commands, preserved as data | 164 |
| Obsolete script 2004, preserved as data | 235 |
| Remaining translation candidates, including diagnostics and test menus | 17,947 |

The gate counts 480,177 bytes including terminators and excluding padding. It checks
19,226 reference sites, including different high halves that share one low instruction.
These are static references. Reachability, layout and safe relocation need the marker build.

## Fields

- Each file is a JSON array. The id is `record_scene_HEXOFFSET` or `exe_HEXOFFSET`.
  Offsets are from the start of an unpacked record or the EXE file including the 0x800-byte header.
  Keep duplicates by id. Rows with `status=data` are excluded from translation.
- `jp` preserves punctuation and blanks. Commands are tokens such as `{br}`, `{N01}`, `{H100}`
  and `{Rff}`. `{space}` is the ASCII modifier. `{reset}`, `{continue}` and `{hash00}` stand for
  `*`, `;` and `#00`. Only the debug font tests at 3:4D8/4FC and malformed diagnostic at
  20500:54C contain escaped bytes. See [text.md](text.md) for command lengths.
- `ptr` lists hex file offsets in the same file. A single offset points at a little-endian
  address word. `HI+LO` gives the LUI and ADDIU/ORI offsets, including branch delay slots.
  Account for sign extension in ADDIU. Some LUIs serve many lines, so do not change the
  upper half without checking every use. The scan finds no references inside a string.
- `max` is the original payload budget in **bytes**, excluding NUL. For embedded labels
  it includes available padding. `fixed` means keep the location and field size, zero-padding
  unused bytes. The card title at EXE E8C is copied as 29 bytes at 8001E8C0 for the BIOS.
  Two labels have no direct reference (EXE 4524 and 30101:23F4). Keep them in place.
- `box` is a provisional group for measurement. Diagnostic labels include the TALK names
  passed to the error routine at 8001C10C. Debug or error text may need a viewer to exercise.
  `en` starts empty. `--lang` selects the target field for a separate dump.

## Coverage and exceptions

The exact EXE and secondary pool bounds are in `extract.POOLS`. Each overlay starts with a
word followed by a pool ending at the first stack frame setup. Skip zeros, code addresses
in switch tables, and three integer settings at 30001:534. Only bytes through the first NUL
belong to an ordinary string. Alignment bytes may be nonzero. Five records have no pool
(1472, 1476, 1479, 1486, 1488). Also check the following after code.

| Record | Contents |
|---|---|
| 1480 | 24 unit labels and their pointer table |
| 1491 | 138 labels at +9 of 44-byte scene records |
| 1492 | three pools of animation menu labels interleaved with address tables |
| 1494 | eight dialogue choices at CB98, pointer table at CC68 |
| 1555 | 78 labels at +4 of 12-byte records, 523 at +8 of 44-byte sound records |

The gate searches the unpacked data for kana runs and character names before consulting
the extracted spans. It also checks three consecutive font glyphs and pointed-to strings
as short as one glyph in the EXE and overlays. The EXE's sorted font table and two
increasing u16 sequences at 5C020 and 5C140 produce false matches. Two switch targets
in 1484 start with JAL instructions resembling 揺. EXE 5C0D6 is numeric table data.
Section 0 consists entirely of 1,471 TIMs checked to their ends. In sections 2–5 the
only kana runs are two copies of ブメニ surrounded by binary data in record 2125.
No character names matched outside the EXE and overlays. This check cannot prove coverage
of text drawn as pictures, speech, or strings assembled by instructions at runtime.

## Why 2004 is treated as unused

Verified on the originals. The scene table at EXE 5B194 contains 95 ids, exactly the
section 1 set minus 2004. The loader at 8001AE24 needs an entry to call the overlay.
Record 1493 has the same first word (11) as 2000, but its internal jumps and **all 235**
string references fit 800BBE48 instead of the current overlay base. Its first string is
at 800BBE4C. The debug scene selector in 1491 sends the exam sequence to 2050, which
shares 150 distinct strings with 2004. The immediate 2004 in 4020 is an argument to
8001A1C0, not a scene load. The evidence points to a superseded script. Keep its bytes
intact and exclude it from the playable scene list.
