# Release playtests

## Version 1.0

No issues reported in the eleven sessions. These are samples taken from fresh
English boots, using the scene warp to reach each starting point. They supplement
the scripted tours and text viewer. There was no choice prompt in these samples.
An additional cold boot called the episode 2 choice routine directly with
`tools/debug/boxes.lua` and `PROBE='choice'`. All three choices fit in the
window (`work/qa/rc_choice/final.png`). This only verifies their display.

| Session | Scene | Last step | What was played |
|---|---:|---:|---|
| ep01 | 1010 | 0010 | Daichi wakes up and sees Mutsumi |
| ep02 | 2000 | 0011 | Kama's assessment and Muse waking |
| ep03 | 3000 | 0010 | Ishtar appeals to Shin |
| ep04 | 4000 | 0012 | The Absent Heart and Artemis's introduction |
| ep05 | 5000 | 0010 | Urania and Ishtar's exchange and counterattack |
| ep06 | 6000 | 0010 | Seaside school notice, Iwama's daydream and Mutsumi's rebuke |
| ep07 | 7000 | 0010 | Muse's arm, assembly and homeroom |
| ep08 | 8000 | 0009 | Kaguya explains the curse and Daiba asks about the princess |
| ep09 | 9000 | 0011 | Fleet attack through Daichi's warning to Muse |
| ep10 | 10000 | 0011 | Daichi's flashbacks and awakening |
| battle | 20100 | 0014 | Opened Command, chose Move, confirmed a tile and saw Attack selected |

Keep the individual reports and steps in `work/qa/play/SESSION/`. For a new
candidate, archive the old session directories before `python -X utf8 tools/playtests.py --start`.
Read each start before dispatching a playtester with [the brief](playtester-brief.md).
Export issues here with `python -X utf8 tools/skill.py play.py SESSION --export SESSION/report.md`.
Reproduce each on the original and the candidate, then record the fix or ruling here.
