# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `tools/latin.py` | Original pixel lettering drawn for this project | MIT | yes | English variable-width game text | 95 ASCII glyphs in 12px cells, variable advance, up to 9 ink rows |
| `fonts/ArchivoNarrow.ttf` | github.com/google/fonts `ofl/archivonarrow` (variable, fetched 2026-12-28) | SIL OFL 1.1 (`OFL-archivonarrow.txt`) | yes, as drawn pixels | printed signs, captions, ending credits | none |
| `tools/gfx_battle.py` | Original 3x7 pixel lettering drawn for this project | MIT | yes | battle interface labels, two long attack names | - |
| `fonts/KaushanScript-Regular.ttf` | github.com/google/fonts `ofl/kaushanscript` | SIL OFL 1.1 (`OFL-kaushanscript.txt`) | yes, as drawn pixels | brush lettering: inn, bath curtains, posters | none |
| `fonts/LibreBaskerville.ttf` | github.com/google/fonts `ofl/librebaskerville` | SIL OFL 1.1 (`OFL-librebaskerville.txt`) | yes, as drawn pixels | date and place cards | none |
| `fonts/PatrickHand-Regular.ttf` | github.com/google/fonts `ofl/patrickhand` | SIL OFL 1.1 (`OFL-patrickhand.txt`) | yes, as drawn pixels | handwriting: calendars, chalkboard, notes | none |
| `fonts/PlayfairDisplay.ttf`, `PlayfairDisplay-Italic.ttf` | github.com/google/fonts `ofl/playfairdisplay` (variable) | SIL OFL 1.1 (`OFL-playfairdisplay.txt`) | yes, as drawn pixels | episode titles | none |

The OFL fonts only draw the English pictures (`tools/gfx.py`): the patch carries pixels, not font files.
