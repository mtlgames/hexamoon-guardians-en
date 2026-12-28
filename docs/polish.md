# Polish list

Minor review findings left for later, one `- [ ] id - note` per line; tick `[x]` when fixed or `waived: reason`.

Phase 6 applied the Minor findings together with the Important ones, straight from the reports. Findings turned down there:
rewordings that broke a ruling in `glossary.md`, replaced a joke that works with a flat line, or needed more bytes than a
test-menu field holds (`batches.py fix` refuses those). From the harness's reviews of phase 6:

- [x] 1528_5020_00E44 - Lune talks to Diana but named her as a third person: now "for hurting you both, Diana!"
- [ ] chapter-branches - `tools/batches.py chapters` prints alternative paths one after the other without a label (chapter 8:
  1505_3000_00AA4 three times). Label choice, path and rejoin, from a list of the known branch points if the walk stays linear.
- [ ] gfx-outside - nothing checks a redraw for changes outside the lettering. Give each picture in `gfx/*.json` the area it may
  change, apart from its clear areas; compare with the original; list reviewed exceptions (row 618: wider English lettering).
