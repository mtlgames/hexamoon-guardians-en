# Who speaks, and which lines share a window

`tools/speakers.py` reads it from the scene overlays' code and writes `speakers.tsv` (id, speakers, `window:row`, one per use).
`tools/readable.py` and `tools/batches.py` read that table.

- A script opens a window with one of the EXE's name functions, `80048EE8` to `80049978`. Each clears the window (`8002EB94`) and
  prints one `{Nxx}` plate. `8001A2A0(string)` appends a row, `8002EA24` waits until it is shown, `80048D14` ends the window.
  **verified** by disassembly and by reading the resulting scenes in order.
- Plates: image 88 (`work/unpacked/0088_9800.bin`, 256x256), cells of 64x16, 4 per row, from y 48; plate N is row N/4, column N%4.
  Names 0 to 51 were read off the image: see `NAMES`. Plate 47 reads キャスリオン or キャプリオン (**guess**: Caslion).
- The walk is linear. Where a branch or a caller opened the window, the speaker is `?` (about 610 lines).
- Story windows never use more than 3 rows, so a window's last row may hold the unused ones with `{br}`. Battle-map scenes (2xxxx) keep
  adding rows to an open window: there each string keeps the Japanese row count.
- `♪ ○ × △ □` survive the font change; every other character must be printable ASCII. `tools/latin.py` does not encode those five yet.
