# Hexamoon Guardians · English patch {VERSION}

This unofficial fan translation is for the two [Japanese PlayStation discs](https://psxdatacenter.com/games/J/H/SLPS-02641.html)
SLPS-02641 and SLPS-02642. You need your own copies. This package contains two
xdelta patches and this guide. Please share only the patches, never pre-patched images.

## Apply both patches

1. Keep the originals safe. Use the single-track BIN/CUE format and compare the
   raw BIN files with the checksums below. See the [Redump catalogue](http://redump.org/discs/quicksearch/hexamoon/).
2. Extract the ZIP. Put both original BINs and the patches in one folder. With
   [xdelta3](https://github.com/jmacd/xdelta/releases) on your path, run these
   commands there. Each writes a new BIN. The CUE files do not need patching.

```sh
xdelta3 -d -B 682675056 -s "Hexamoon Guardians (Japan) (Disc 1).bin" Hexamoon_Guardians_EN_v{VERSION}_Disc1.xdelta hexamoon_en_disc1.bin
xdelta3 -d -B 714445872 -s "Hexamoon Guardians (Japan) (Disc 2).bin" Hexamoon_Guardians_EN_v{VERSION}_Disc2.xdelta hexamoon_en_disc2.bin
```

3. Check the English BINs against the results below. Save each of these three-line
   blocks as a plain text file beside the matching new BIN. Make sure the extension
   is `.cue`.

**hexamoon_en_disc1.cue**

```text
FILE "hexamoon_en_disc1.bin" BINARY
  TRACK 01 MODE2/2352
    INDEX 01 00:00:00
```

**hexamoon_en_disc2.cue**

```text
FILE "hexamoon_en_disc2.bin" BINARY
  TRACK 01 MODE2/2352
    INDEX 01 00:00:00
```

4. Cold boot `hexamoon_en_disc1.cue`. Old emulator states can restore stale code or
   Japanese text. Use memory card saves. When the game asks for disc 2, use the
   emulator's change-disc command and select `hexamoon_en_disc2.cue`.

Circle confirms or advances dialogue. In battle, select a command with the
directional pad and press Circle. After choosing Move, select a tile and confirm.

### Original BINs

```text
{BASE}
```

### English BINs

```text
{PATCHED}
```

## Translation status

| Part | What to expect |
|---|---|
| Dialogue and choices | English in all ten episodes |
| Menus, attacks, battle commands and system text | English. The console's memory card manager shows HEXAMOON. |
| Title, signs, cards and other graphics | English. The opening movie still shows the Japanese reading of the logo. |
| Name entry | Names are fixed. |
| Movies and songs | Original Japanese audio. Spoken movie lines have English subtitles. The opening song has no lyric subtitles. |
| Ending credits | English with romanized names |

## Known limits

- Both discs were tested in PCSX-Redux qa-3. Its headless drive stopped reading
  after opening the lid even with the original discs, so QA simulated the lid
  status for the swap. Real hardware and every choice path remain unverified.
- PHY means physical damage and IMP means impact. A speaker change within one
  window can leave the previous name on screen. Fragmentary marks on clothing
  and scenery remain, as do the brush characters in one subtitled attack.
- Some staff readings and the spellings De-Rinja, Ka-Vine, Va-Luga and Leodegrance
  Greisen are provisional. Unused developer menus can lose their first rows.

## Credits and feedback

Hexamoon Guardians © 2000 IPC / Studio OX / ZEROSYSTEM. This independent project
is unaffiliated with the rights holders. The fan translation, engineering and QA
used extensive AI assistance, including Codex review. The team drew the dialogue
and battle fonts. Artwork uses Archivo Narrow, Kaushan Script, Libre Baskerville,
Patrick Hand and Playfair Display under the SIL Open Font License.

[Report a problem](https://github.com/mtlgames/hexamoon-guardians-en/issues)
with the patch version, disc, scene, emulator and a screenshot or save if possible.
