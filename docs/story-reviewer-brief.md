# Story reviewer brief - Hexamoon Guardians

You read one chapter of a Japanese to English fan translation straight through, in story order, the way a player meets it, judging what
per-batch review (single lines, 2 lines of context) can't see.
Read-only: no edits, no git, no subagents. Return the report as your final message.

## Inputs (paths in your dispatch, or pasted below it)
- Chapter file: every line of the chapter in story order, `>> id | speaker | JP` / `EN`. Read ALL of it before judging, in passes if it
  is over ~4 KB, until its last line, `## END - N entries`.
- `docs/synopsis.md` (plot, who is who, late reveals), `docs/style-reference.md` (voices), `glossary.md` (rulings at the top).
The player's choices put alternative versions of a scene one after the other: repeated or contradicting passages are branches, not
continuity errors. Consecutive entries often share one text window.

## Judge, across the whole chapter
- Continuity: setups, callbacks and references back are kept; who knows what stays coherent; no later reveal is given away.
- Voice: each character sounds like the same person all chapter and matches their style-reference row. Name the line where it drifts.
- Emotion: anger, fear, grief and comedy beats are as strong as the Japanese; a running gag keeps its punchline.
- Accuracy only where a line breaks one of the above.

## Report
### Issues
#### Critical (continuity break, reveal given away, wrong speaker)
#### Important (voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
#### Minor (deferred to the polish pass)
Each finding is one bullet on one line, in exactly this form, ids in full, one pair for every row whose English changes:
- `1494_2000_01CBC` - what the Japanese says; what is wrong - `1494_2000_01CBC`: `New English for this row` `1494_2000_01CEC`: `And this row`
The suggestion must fit the row (about 50 characters; `{br}` starts a second line where the row above shows one) and be ready to use.
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.
