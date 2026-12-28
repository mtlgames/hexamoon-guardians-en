# Polish list

Minor review findings left for later, one `- [ ] id - note` per line; tick `[x]` when fixed or `waived: reason`.

Phase 6 applied the Minor findings together with the Important ones, straight from the reports. Findings turned down there:
rewordings that broke a ruling in `glossary.md`, replaced a joke that works with a flat line, or needed more bytes than a
test-menu field holds (`batches.py fix` refuses those). From the harness's reviews of phase 6:

- [x] 1528_5020_00E44 - Lune talks to Diana but named her as a third person: now "for hurting you both, Diana!"
- [x] chapter-branches - `tools/batches.py chapters` prints alternative paths one after the other without a label (chapter 8:
  1505_3000_00AA4 three times). waived: it shapes only what a story reviewer reads, both rounds are done (D16), and a
  later change is reviewed as an excerpt of its own. No player sees it.
- [x] gfx-outside - `tools/gfx_outside.py` compares every redraw of `gfx/*.json` with the original; the 21 places where
  English lettering runs past a clear area were looked at and are listed in `gfx/exceptions.tsv`.

From the visual QA of phase 8:

- [x] 30001-menu - waived: the programmers' test menus of scenes 30001, 30100 and 30101 lose their first rows (416
  letters on 30001; the text layer holds 256). No player reaches it, and the longest real screen has about 210.
