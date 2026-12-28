# Phase 5 marker build

Run `python -X utf8 tools/marker_check.py` from the root. It builds both discs,
compares the raw Mode 2 sector payloads for the program and archive with the patched
files, boots both, and checks the marker tour and the skill's `boxes.py`.
Add `--fresh` to rerun every interpreter route. The tour caches a shot and log
against the program, archive, cue, Lua, driver and route. A change to a proof file
invalidates its cache. Shots live under `work/qa/shots/markers`. No ROM, patched
bank, state or tour image belongs in git.

## Insertion and font

Verified on the marker images. `build.py` keeps the original XML and unedited
trees. Only the generated `marker.xml` files point to the replacements. The
font TIM and all 96 section 1 overlay records are raw. Their sizes, the entire
archive index and the disc layout stay fixed. `identity_check.py` still uses
the pristine path.

`work/marker/addresses.tsv` maps on-screen tags to script IDs, relocated RAM
addresses and stored lengths. `text.tsv` is the export used by the width gate.
Tags normally contain a three-digit base-36 ordinal in sorted file order.
Very short fields use compact tags. Clock components retain the functional
digits, colon and space. The card title uses full-width parentheses.
The 399 data entries keep their original bytes. The 17,947 marked entries
include 449 relocations into unused bytes of other marked fields. Each new
address keeps the old LUI value. Full pointers and ADDIU/ORI low halves are
checked against the old target before patching. No writes to alignment gaps,
overlay tails or the apparent zero run at EXE 5C280 (live references).

* `tools/latin.py` defines printable ASCII, advances including spacing and
  the font replacement in plane 0 of TIM 89, cells 128 through 222. The original
  12x12 sprite size remains. `tools/latin.asm` assembles in `work/marker` via
  armips with warnings fatal. The retired portion of the sorted kanji table
  holds widths at 80011B00, marker phrase at 80011B80, code at 80011C00 and
  parse scratch at 80012000. The first 128 original table entries stay sorted
  and searchable, including generated SJIS digits. Private icons F040-F04A
  retain direct cell indices. The title preview tests the legacy path.
* Stored bytes 80-DE represent ASCII 20-7E. Low bytes retain the original
  commands. ED28 scans by single bytes, E630 consumes one encoded character,
  and E884 stores a zero high byte in the original two-byte C-variable slots
  (16 characters). D2D0 chooses the tile, D7C4 advances by the width table,
  and D4DC wraps at the right edge. Insert explicit breaks before a word
  crosses the pixel limit. No automatic English word wrapping.
* DF,count expands to that many characters of the test phrase before parsing.
  This keeps stress lines in small pools. Drop the expansion hook at E19C
  for release unless a real dictionary is needed. Keep the parser single-byte.
  The marker build exercises the renderer, not the storage size of final prose.
  Check the real script against each bank, preserved commands and C variables
  once translations exist. The translated viewer must use matching bank bytes,
  e.g. `--var "VIEWDIR='work/marker'"` with the marker disc and the relocated
  addresses. The default viewer input in `work/unpacked` is for the JP discs.

## Layout evidence

Use [the measured limits](../boxes.tsv) and `marker.group(row)` when making
batches. The extracted box field is provisional. All measurements are for
320x240 output. `tools/debug/boxes.lua` logs the actual window at 8007AFE0,
each parser call and each glyph position. The gate reads every marker back,
checks widths and line counts, then compares foreground pixels for the measured
rows against the font and verifies the advances. The ASCII shot includes two
spaces, literal command punctuation and both missing lowercase letters.
Markers can end mid-word to reach the measured edge.

- Story, battle and recap use x10, width 300, y189, row step 14. Three full
  lines at 288px clear the wait indicator on row three. Name plates are
  graphics above the window. Keep the original number of rows per call.
  The original fits 25 JP cells before the smaller English safety allowance.
- The 2000 choice routine at 800E5D90 reads the table at 800EB0E8. It drew
  three rows in the same window when called directly. Its ordinary route
  was not established. The original two full-width spaces reserve 24px.
  The marker measures the text alone. Restore the indent for English.
- The options bar spans x68..165. Align the two settings with the original
  highlights by padding to their x coordinates. The marker stress-tests
  the whole row. Labels and ON/OFF alignment need checking in phase 7.
- The load screen shows four consecutive 276px prompts. Five original long
  card strings self-wrap past 23 JP cells. Two diagnostic strings and seven
  test-menu strings exceed the first row of their representative windows.
  The old fixed step wraps to the next row in those windows. Shorten or
  pre-wrap English within the existing row count. Enforce the 255 live glyph
  limit across the whole window, including headers, repeated rows and footer.
- The slot test enters 8001F1FC with a synthetic directory in unused viewer
  scratch. It calls the game's formatter at 8001EA9C. The time prefix uses
  six single-byte fragments. Keep each slot label within 16 bytes so the
  combined text including NUL fits the original 23-byte copy. Budget the
  whole list when ten slots are occupied. The header previews the actual
  28 bytes of BIOS metadata at 8001068C as 14 legacy cells in the game.
  The external BIOS menu was not tested. The save prompt and answer bar
  come from the ordinary end-of-episode warp.
- The tour calls the real disc-change and fatal-error routines at 8001D260
  and 8001C10C from a cold boot, using RAM-only debug calls. The former
  wrapped a 276px stress marker, then held 192px on one row. Test program
  3 shows the debug menu. Debug records have additional fixed byte limits.
  These are representative layouts, not proof of every branch, record or
  hidden test sub-menu. The checks exclude movie speech, text in images,
  untranslated assets and any strings the extractor missed.
