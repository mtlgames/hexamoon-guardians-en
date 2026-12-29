# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-28 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order, given name first (owner's standing answers for every game). |
| D2 | 2026-12-28 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons (standing answers). |
| D3 | 2026-12-28 | Credits | stay Japanese, translate | English (standing answers). |
| D4 | 2026-12-28 | Abbreviations | engine work first (default), abbreviate | Not asked; the skill's default holds: full names and terms, engine work before shortening. |
| D5 | 2026-12-28 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); the original Japanese logo stays only if it has no official English version (standing answers). |
| D6 | 2026-12-28 | Specs and plans | need approval, pre-approved | Pre-approved: go through every checkpoint without asking (standing answers). |
| D7 | 2026-12-28 | Saves or savestates the user has | - | None provided; build the debug tool (standing answers). |
| D8 | 2026-12-28 | Review agent for independent reviews | claude, codex, opencode, antigravity | codex, run with the skill's `scripts/review_agent.py` (harness setting; it wins over this file). |
| D9 | 2026-12-28 | Publishing | - | The run ends at a built and verified release zip: never `gh release create`, never change the repo's visibility (standing answers). Replaced by D25. |
| D10 | 2026-12-28 | Words the princesses mishear (written in katakana in the Japanese) | gloss, plain English, English in single quotes | Single quotes, split or respelled when the sound is the joke ('Vol-un-teer', 'skool-fest'). Agent's choice under D6; list in `glossary.md`. |
| D11 | 2026-12-28 | Pictures left in Japanese | none, a few | Six: a scroll cut in half by the picture's edge (two lights) and half a letter in a costume's fold (four cels). Nobody can read them as words. Daichi's 男 poster is redrawn as MAN. Agent's choice under D5 and D6. |
| D12 | 2026-12-28 | Kana line over the English logo (title screens 84 and 408, movie MOV99999) | keep, drop | Dropped on the title screens; in the movie it stays unless phase 7 re-encodes that movie anyway. It only repeats the logo. |
| D13 | 2026-12-28 | Subtitles for the opening song (MOV99999) | subtitle the lyrics, leave it | Left alone: a song, not dialogue, and speech recognition of sung lyrics is too unsure to print as fact. Spoken lines and shouted attack names are all in `script/movies.tsv`. |
| D14 | 2026-12-28 | Programmers' test menus (sound, movie and background lists) | leave Japanese, translate | Translated, short and literal: a player can reach them with the debug tool or a cheat code. |
| D15 | 2026-12-28 | Brush kanji in the movie MOV00021 (絶闘魔戦龍神斬) | redraw frame by frame, keep under subtitles | Kept as art: each is spoken as it appears, and the subtitles carry the English. Agent's choice under D5 and D6. |
| D16 | 2026-12-28 | When the story pass is finished | re-review until a round finds nothing, two rounds | Two full rounds by codex. After round 2 its Critical and Important fixes go in and the chapter is recorded as `fixed`; open-ended rounds only trade one good wording for another. Agent's choice under D6. |
| D17 | 2026-12-28 | How findings are closed, and text that changes after round 2 | trust the note "applied or turned down", a ledger; review the chapter again, review the change | Every Critical and Important finding has a row in `docs/review/findings.tsv`: the corrected English, or the reason it was turned down. Text changed or added after round 2 (movie subtitles too) gets one review of those lines in context (`tools/review.py changes`), then `tools/findings.py record`; the chapter's two rounds stay the limit (D16). Agent's choice under D6, after the phase 6 review. |
| D18 | 2026-12-28 | Memory card manager title (28 bytes, 14 full-width cells) | cut "Guardians", abbreviate, patch the BIOS title copy | `ＨＥＸＡＭＯＯＮ`: the series name whole, no abbreviation. It shows only in the console's card manager. A longer copy stays possible. Agent's choice under D6. |
| D19 | 2026-12-29 | Nine stand-in portraits (a 丁稚 watermark with a classmate's name and a mood) in the alternate slot beside finished portraits | redraw, keep | Kept: developers' placeholders where a second portrait was never drawn, not game text. If QA ever shows one on screen, redraw it. Agent's choice under D5 and D6. |
| D20 | 2026-12-29 | Staff and cast names on the ending credits | - | Hepburn readings by the agent: no official English credits were found (D2). Voice actors and known animators are reliable; many staff names are guesses from the kanji. |
| D21 | 2026-12-29 | Words drawn on the small battle interface | abbreviate, smaller font | Full words in a 3x7 pixel font (`tools/gfx_battle.py`). The two round damage-type marks have room for three letters: PHY and IMP for 物 and 衝. Agent's choice under D4 and D6. |
| D22 | 2026-12-29 | Spelling of フォイゾン | Foison, Foyson | `Foyson`: the game's own battle interface prints FOYSON in Latin letters, the official spelling D2 puts first. |
| D23 | 2026-12-29 | How movie subtitles reach the screen | re-encode the movies, paint at run time | Run time: the patch carries no game footage and the movies stay as shipped. White letters, black outline, no box, no speaker name. Agent's choice under D6. |
| D24 | 2026-12-29 | Name plates the original gets wrong | leave, correct | The two whole windows under the wrong name are corrected (Mutsumi's in 3010, Diana's in 3071): the voice and the words agree, and in English the slip would read as our mistake. Rows that share a window with another speaker stay as they are. Agent's choice under D6. |
| D25 | 2026-12-29 | Publishing 1.0 after the subtitle timing fix | new number 1.1, 1.0 | The user: release as v1.0 (the first 1.0 ZIP never left this PC), publish, then clean up. Public repo and a GitHub release, like the sibling games. |
