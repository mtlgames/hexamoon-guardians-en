# Release playtests

## Version 1.0

Played again on the build with the measured subtitle times. Eleven sessions, no blockers, eight small notes, each
ruled below. These are samples taken from fresh English boots, using the scene warp to reach each starting point. They
supplement the scripted tours and text viewer. There was no choice prompt in these samples.
An additional cold boot called the episode 2 choice routine directly with
`tools/debug/boxes.lua` and `PROBE='choice'`. All three choices fit in the
window (`work/qa/rc_choice/final.png`). This only verifies their display.

| Session | Scene | Last step | What was played |
|---|---:|---:|---|
| ep01 | 1010 | 0019 | Daichi wakes up and talks with Mutsumi |
| ep02 | 2000 | 0015 | The infirmary, up to Muse's "Please do not scold her!" |
| ep03 | 3000 | 0015 | The throne room and the dining hall |
| ep04 | 4000 | 0014 | The Absent Heart, Artemis and Jersey |
| ep05 | 5000 | 0015 | The counterattack and Muse's nightmare |
| ep06 | 6000 | 0016 | Seaside school notice and the classroom |
| ep07 | 7000 | 0014 | Muse's arm, the corridor and homeroom |
| ep08 | 8000 | 0013 | Yagi Inn, the curse and the doctor |
| ep09 | 9000 | 0013 | Fleet attack, with the Magnum Anchor movie |
| ep10 | 10000 | 0017 | Daichi's flashbacks up to Muse on the Gandharva |
| battle | 20100 | 0031 | Every command but Rescue, three turns, the movies of all four attacks: each subtitle comes with its picture |

### Reports and rulings

- [x] step 0008 - text - ATTACK menu, first entry - the 3-pixel-wide N looks like a D, above "Deadly" with a real D; it first read as "Dormal" (low severity: the bar below prints NORMAL) - "Normal" - waived: read at 4x it is an N, and the bar below repeats the word in capitals
- [x] step 0012 - wording - infirmary, Daichi - odd line break: "Yeah," stands alone on the first row and the sentence goes on in lower case on the second, though both fit on one row - "Yeah, / we could even talk inside the robot...??" - waived: two strings shown one after the other, as in the Japanese; the first is shared with another window
- [x] step 0003 - wording - throne room, Ishtar - odd line break: "...And yet" stands alone on the first row and the sentence goes on below, though both fit on one row - "...And yet / I am to receive no punishment at all...!?" - waived: the pause between the rows is the original's
- [x] step 0010 - wording - corridor, Iwama about Mutsumi - reads as if Mutsumi already has children; the Japanese (将来は教育ママになりそうじゃ～) says she will be that kind of mother one day - "Her kids had better get straight A's, I tell ya!" - waived: the wording chosen in the review (`docs/review/findings.tsv`, 1540_7000_003F8); a joke about the mother she will be
- [x] step 0010 - wording - Yagi Inn at night, Doctor - one window opens and closes with "Well," - "Well, the damage is only under the skin, and there's no sign of infection. Keep her resting for a while and she should be just fine. Well, take care." - waived: the Japanese has ま、 in the same place, the doctor's way of talking
- [x] step 0005 - wording - battle, Daichi to Muse - step 0006 shows the two sharing one cockpit, so the threat is above both of them; the Japanese (上だ！) names no one - "Muse! Above you!" - waived: a natural warning, the meaning is clear
- [x] step 0008 - wording - Kama in the infirmary, second line of the window - reads as a fragment after "You're awake?" and "color" is unclear (he means Daichi's complexion) - "And with such good color, too." - waived: 顔色いいじゃない, said at a sickbed; the next line is about the fever
- [x] step 0015 - wording - Muse interrupts after Daichi asks what the Gandharva is - no story has been mentioned, so "That story" sounds literal; she means the explanation Daiba is about to give - "That story... Please let me hear it as well." - waived: Muse's formal voice, and Daiba tells it in the next lines

Keep the individual reports and steps in `work/qa/play/SESSION/`. For a new
candidate, archive the old session directories before `python -X utf8 tools/playtests.py --start`.
Read each start before dispatching a playtester with [the brief](playtester-brief.md).
Export issues here with `python -X utf8 tools/skill.py play.py SESSION --export SESSION/report.md`.
Reproduce each on the original and the candidate, then record the fix or ruling here.
