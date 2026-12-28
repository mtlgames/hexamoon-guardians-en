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
| D9 | 2026-12-28 | Publishing | - | The run ends at a built and verified release zip: never `gh release create`, never change the repo's visibility (standing answers). |
