# Translation reviewer brief - Hexamoon Guardians

You review one batch of a Japanese to English fan translation. Read-only: no edits, no git, no subagents.
The check tool already enforced ids, control codes, encoding, width, glossary spellings and stub lines: judge translation quality.
Return the report as your final message; the controller saves it.

## Inputs (paths in your dispatch, or pasted below it)
- Pairs file: every translated entry as `>> id | JP` / `EN` with 2 context lines either side. Read ALL of it, in passes if it is over
  ~4 KB, until its last line, `## END - N entries`; state N in your report.
- `glossary.md` (rulings at the top), `docs/style-reference.md`, `docs/synopsis.md`.
Consecutive entries often share one text window: English words may sit in a neighbouring row. That is not an omission.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning. Quote the JP and say what it means.
- Consistency: glossary names exactly; honorific relationships stable within a scene.
- Jokes and wordplay that lost their punch; abbreviated names or terms; stock phrases that read awkwardly in English.
- Voice, against each speaker's style-reference row: quirks, register and emotional intensity must come through.
- Reveals listed in the synopsis given away early.
- Naturalness: calques, stiff lines nobody would say.
Report only what you can support from the Japanese. A different but equally good wording is not an issue.

## Report
### Issues
#### Critical (meaning reversed, broken grammar around a code, wrong speaker, reveal given away)
#### Important (clear mistranslation, glossary inconsistency, abbreviation, a character's voice flattened, joke dead)
#### Minor (style)
Each finding is one bullet on one line, in exactly this form, ids in full, one pair for every row whose English changes:
- `1494_2000_01CBC` - what the Japanese says; what is wrong - `1494_2000_01CBC`: `New English for this row` `1494_2000_01CEC`: `And this row`
The suggestion must fit the row (about 50 characters; `{br}` starts a second line where the row above shows one) and be ready to use.
### Assessment
Approved | Needs fixes - one sentence why.
