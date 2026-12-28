# Visual-QA reviewer brief - Hexamoon Guardians

You review contact sheets from the English build's QA runs and give each one a verdict. Read-only on everything except
your one verdict file: no edits to the repo, no git, no subagents. Read long files in parts (offset and limit).

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file, and `glossary.md`. The original's sheets, where they exist, have the same ids under `work/qa/tour_jp/`.

## Judge
The game is a school comedy with robot battles. The screen is 320x240. A message window holds up to three rows of white
text; a name plate (green letters on a blue panel) says who speaks, and narration has none.

The kinds of sheet, by id:
- `view/...`: message windows, 22 a sheet, each labelled with its number. They were drawn one after the other by the
  game's own code over one unrelated picture: ignore the picture, the missing wait icon, and the order of the lines.
  Judge every row's letters and spacing, the plate, and that nothing touches or crosses the window's edge.
- `..._sNN` (a scene number): whole screens from playing that scene, one tile per new picture. Judge the picture (any
  Japanese writing drawn in it), the plate, the menus and panels.
- `movies/...`: subtitles on the movies, two shots per line (just after it appears, just before it goes).
- `menus/...`: title, options, save, load, prompts and error screens.
- `credits/...`: the ending credits.

An `issue` is any of:
- Japanese (kana or kanji) still visible in text, a plate, a panel or a sign;
- text overflowing its box, clipped by a frame, running off screen, or over another text;
- text off-centre where it is meant to be centred: a plate's name, a button, a highlighted option;
- garbage tiles, wrong or missing letters, stray pixels across letters;
- a word split in the middle at the end of a row; words run together without a space;
- an empty window or panel where text belongs;
- a letter covered by an icon or cursor; text left over from the previous screen;
- a name that differs from the glossary; an obvious spelling or grammar mistake.

A defect that repeats is an `issue` on every sheet it shows on. "Looks systematic", "minor" or "nit" is never a reason
for `ok`. Name the tile's label and quote the text.

Standing non-bugs, `ok`:
- a sentence that starts in the middle or ends without a full stop: scripts spread sentences over rows and windows;
- a short last row, or a window with one short row: the row breaks follow the voice acting;
- dialect and slang (doin', gonna, y'know), stretched words (Daichiii), noises (Bzzt, Grrr), invented words of the Moon
  language, and words in 'single quotes' that a princess mishears;
- in any `view/` sheet: programmers' file and function names (TALK02000, talk20300, ttBetBattle03), which the game draws
  only on its error screen;
- `view/` sheets of the banks 1480, 1484, 1489, 1491, 1492 and 1555 and of `exe`, and `menus/test_...`: programmers' test menus, single digits
  and error codes, clipped or terse on purpose;
- 1497_0315: Daichi's "Huh!? The d-day after tomorrow!?" as the third row under Iwama's plate (the original's own slip);
- 1491_0085: the underscore after "Before 1st battle" (a cursor in the original); 1496_0406 'Per-vert' (another word than
  the glossary's 'Pur-vert'); "The resign crew!" without quotes;
- `!!` and `...` are narrow in this font: at sheet scale they can look like `!.` and `..`; report them only when sure;
- a fade, a cross-fade between two pictures, a flash, a black tile, a picture still loading;
- the logo, FOYSON, VOLTAGE, OFF, HIT, CRI and other Latin lettering that the original has too;
- PHY and IMP on the round damage marks (there is room for three letters);
- the brush-written kanji that fly past in the movie MOV00021, which the subtitles translate;
- kept on purpose (D11): the hanging scroll with half a brush character (inn rooms, 7010), the red mark on the cow
  costume or shirt, the crest in the diamond on the inn's curtain between YA and GI; and scribbles on classroom notice
  boards that are no letters at any zoom;
- the handwritten "Full moon!" across the dates of a calendar: the original's note covers them too;
- the last line of a scene still in the window while the next picture fades in, and a window emptied between two lines
  (the plate can stay up);
- battle screens: "COM" beside ATTACK, menu words overlapping while the menu slides in, a unit's name touching the
  panel's lower border;
- "Empty" and "Cancel" of the load and save screens over the logo; "Jersey : ?" in the test menus of 30001, 30100, 30101;
- anything that is the same in the original's sheet, except Japanese writing.

## Verdicts
One line per id in the chunk: `id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then a short summary: counts, and the issues one per line.
