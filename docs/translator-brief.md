# Translator brief - Hexamoon Guardians (PlayStation, 1998-99)

You translate part of the Japanese script of Hexamoon Guardians into English for a fan patch. A school comedy with giant robots and a
sad secret: fast banter, running gags, then real feeling. The hero is Daichi Godo, a lazy, warm-hearted student.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the next. Do all
translation yourself, by reading and writing: no subagents, no machine translation, no scripts that generate English.
Read files over ~4 KB in parts (Read with offset/limit); a whole read of a big file may come back cut.
Don't edit anything outside `work/tl/<batch>.out.tsv`; don't touch `tools/`, `script/`, `glossary.md` or git.

## Read first
1. `docs/style-reference.md` - character voices, layout habits, example pairs. Match the voices.
2. `docs/synopsis.md` - plot, who is who, the late reveals. Give nothing away early.
3. `glossary.md` - rulings, style rules and fixed lines at the top and bottom are binding, as is every table row.
   `build/terms_<batch>.txt` lists the rows met in your batch.
4. The scene digest for your files, `docs/story/notes_<A-H>.md` (your dispatch says which): scenes, jokes explained, callbacks, doubts.
   Its spellings are drafts: the glossary wins.
5. `docs/story/callbacks.md` - lines already in English that later scenes quote. Reuse the words. For a line you can't place, search the
   finished English: `grep` the Japanese in `script/*.json` (jp, en).

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>place<TAB>limit<TAB>Japanese`, in story order.
- **speaker**: from the name plate the game shows. `A/B`: the same string is used by both, so write English that suits both.
  `?`: work it out from the context.
- **place**: `dialogue w22 2/3` is string 2 of 3 in text window 22 of that file. The strings of one window are shown together, one under the
  other: translate the window as one utterance and make its rows read on. You may move words between rows of a window.
  `choice` rows are options the player picks: keep their 6 leading spaces. Rows that are alternatives (branches) are not a sequence.
- **limit**: `288px x2` = each line at most 288 pixels (about 50 characters), at most 2 lines for this entry. Where it says x2 or x3
  you may break with `{br}`; use that before you cut meaning. `Nbytes` is a hard length.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool
`id<TAB>English`, every input id once, same order. ASCII only (and ♪ ○ × △ □ where the Japanese has them): straight quotes, `...`,
`--`. Copy every `{code}` except `{br}`, which you place freely within the limit.

## Validate
`python -X utf8 tools/batches.py check <batch>` from the repo root; fix every reported id until it prints OK.
Try one long line with `python -X utf8 tools/batches.py fit "text{br}more" --id <id>`.
A glossary complaint means the English of that window lacks the ruled word. If the ruled word is wrong there (大地 meaning the ground),
the row lists alternatives; otherwise rephrase so that it fits, and report rows that are wrong.

## Style
- Faithful: keep the information, the order of ideas and the jokes; adapt idiom, not meaning; add nothing, skip nothing. Wordplay must
  land in English (no notes to the reader).
- Keep the speaker audible: じゃ/のう/わし, ぜ/ねぇ, かしら/わよ, drawn-out vowels, stammers and giggles all turn into English devices.
- Write what a person would say. Don't carry over Japanese padding ("That person...", "As expected of...", "It can't be helped").
- Shouts stay short. Vary "..." with the Japanese: a line that starts with …… may start with "...", but don't add any.
- Sound effects as English comics write them. The enemy's language and Muse's Hexamoon speech: transliterate, keep audible names.
- Programmers' test menus and notes: plain, literal, short.

## Never
- Abbreviate a name or term, drop an honorific, translate the reveal, or use a slur.
- Leave a stub on the last row of a window, or break a row inside a name.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`,
`CALLBACK: id - English used - where it should match`.
