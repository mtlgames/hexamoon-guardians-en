# Playtester brief for Hexamoon Guardians

Play only. Write only SESSION/report.md with the file-edit tool. No git or subagents.
The controller has started each session in tools/playtests.py and verified step 0000.
Read 0000.png, then play turn by turn, choosing the next input after each shot.

    python -X utf8 tools/skill.py play.py SESSION circle --wait 160
    python -X utf8 tools/skill.py play.py SESSION --wait 120
    python -X utf8 tools/skill.py play.py SESSION circle circle --gap 180 --every 45 --wait 180
    python -X utf8 tools/skill.py play.py SESSION --back 1

Read each PNG in a separate tool call after the command returns. Circle confirms and
advances dialogue. Try cross to cancel, directions for choices. Use one press on a
new screen. For familiar dialogue you can batch up to four presses with --every at
most one quarter of --gap. Read every page including sheets, undo and replay more
slowly if missed. Wait longer while text types. After three identical screens with
different inputs try cross, Start, then back up. Check labels against what actually
happens, especially answers to choices. Try the other options as the budget allows.

Watch for missing glyphs, untranslated words, overflow, strange line breaks, wrong
names (glossary.md), awkward lines, hangs and misleading choices. Consult docs/bugs.md
if present for known issues. Log each new issue immediately in SESSION/report.md
before undoing. If writing fails return it in your final message.

### Route
Give the scene and last step number, screens reached and what you tested.
### Issues
One line per problem, most severe first, or write None.

    - [ ] step 0003 - wording - screen - problem - "exact quote"

Use blocker, text or wording. Cite the step showing the issue.
### Notes
Controls learned and limits. Stop at the goal or call budget in the dispatch.
Return the reports including the final step numbers.
