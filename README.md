# Hexamoon Guardians English translation

An unofficial English fan translation of **Hexamoon Guardians** (PlayStation, Increment P, 2000).
Daichi Godo has remedial classes to get through. Then a princess falls out of the sky,
and he has to learn to pilot a giant robot, too.

**To play**, you need your own dumps of both Japanese discs. Get the ZIP from the
[latest release](../../releases/latest): two xdelta patches and a README with the steps.
No pre-patched disc images are distributed.
See the build instructions below if you are starting from this repository.

![Title](docs/screenshots/01-title.png) ![Classroom dialogue](docs/screenshots/02-dialogue.png)
![Battle commands](docs/screenshots/03-battle.png) ![Options](docs/screenshots/04-options.png)

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Story and choices | English across all ten episodes |
| Menus, battle commands, attacks, saves and prompts | English. The console's memory card manager shows HEXAMOON. |
| Title, signs, date cards and other graphics | English. The opening movie retains the Japanese reading above the logo. |
| Name entry | The game has fixed names. |
| Voices and songs | Original Japanese audio. Spoken movie lines have English subtitles. The opening song has no lyric subtitles. |
| Ending credits | English, with romanized names |

## Discs and compatibility

Use single-track BIN/CUE dumps of the [Japanese release](https://psxdatacenter.com/games/J/H/SLPS-02641.html)
([Redump catalogue](http://redump.org/discs/quicksearch/hexamoon/)). These hashes cover the raw BIN files.

| Original | Bytes | CRC32 | MD5 | SHA-1 |
|---|---:|---|---|---|
| Hexamoon Guardians (Japan) (Disc 1).bin | 682,675,056 | CD20101F | `0c0d3d8fb27d7e8c3d7ffe0052a42ff6` | `fd970c8b15fa2d19b5d32833c6fe1c2cd2e5aa9f` |
| Hexamoon Guardians (Japan) (Disc 2).bin | 714,445,872 | A12A8EB4 | `88b4cebccd2aa6b31bec5e811aa92886` | `d2a924d99c9c4faf201f8e2bb445ba92564945ae` |

The patched BINs for version 1.0 have CRC32 `BA91ECB8` (disc 1) and `DBC8B165` (disc 2).
Cold boot the disc 1 CUE and use memory card saves. Old emulator states can restore
Japanese text or code. Use the emulator's change-disc command when prompted.

## Known limits

- Tested on PCSX-Redux qa-3. Its headless drive failed to resume reads after opening
  the lid, including with the original game. QA simulated the lid status during the swap.
  The tests sampled all episodes and checked alternate text in a viewer. They did
  not play through every branch or verify real hardware.
- PHY means physical damage and IMP means impact. Some speaker changes share the
  preceding name plate. A few fragmentary marks on clothing and scenery remain,
  as do the brush characters in one subtitled attack.
- Some staff readings and the spellings De-Rinja, Ka-Vine, Va-Luga and Leodegrance
  Greisen are provisional. Unused developer menus can lose their first rows.
  See [project decisions](docs/decisions.md) for details.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build both English discs

Use Python 3.12+ on Windows. Install the [translation skill](https://github.com/mtlgames/translate-retro-game)
for the tool downloads, or supply mkpsxiso, dumpsxiso and armips in the tool folders
listed in [AGENTS.md](AGENTS.md). Put the two BINs named above and matching CUEs in `rom/`.

```sh
git clone https://github.com/mtlgames/hexamoon-guardians-en.git
cd hexamoon-guardians-en
python -m pip install pillow numpy opencv-python pytest
python -X utf8 tools/skill.py fetch_emu.py mkpsxiso
python -X utf8 tools/skill.py fetch_emu.py armips
python -X utf8 build.py
```

Open `build/hexamoon_en_disc1.cue` and keep `build/hexamoon_en_disc2.cue` and
both BINs beside it. To run `python -X utf8 tools/check.py` with dumps present,
first install the emulator and BIOS as described in [AGENTS.md](AGENTS.md) and run
`python -X utf8 tools/marker_check.py` for the [marker proof shots](docs/re/marker.md).

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

The project tools and English translation use the MIT licence. See [font credits](docs/fonts.md).
Hexamoon Guardians © 2000 IPC / Studio OX / ZEROSYSTEM. The Japanese text in
`script/` is included for comparison. This project is unaffiliated with the rights holders.
Please share only the patches.

The translation, tools and testing used extensive AI assistance, including Codex review.
Corrections are welcome.
