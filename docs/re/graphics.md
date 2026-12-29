# Text drawn as graphics (survey)

Survey of 2026-12-28: all 1,307 distinct TIMs in the unpacked archive (`tools/gfx_survey.py`; the numbers below
are rows of its `index.tsv`, which names the files holding each image) and both discs' movies
(`tools/movie_sheets.py`). D5: translate all of it.

**Status (phase 6, 2026-12-28):** every row below is redrawn. The words, places and fonts are in `gfx/*.json`
(`tools/gfx.py`), the name plates (88) in `gfx/plates.txt` and the "From File" tag (1253) in `tools/gfx_plates.py`; both
tools write whole TIM files to `build/gfx/` for the build to import, under the name of every identical copy in the
archive. Six pictures stay Japanese, with the reason in `gfx/rooms.json`: 615 and 623 (a calligraphy scroll cut in half by the
edge of the picture), 641, 646, 651 and 659 (half a letter in a fold of the cow costume). `tools/phase6_check.py` compares the
rows of this table with the specs. Also seen while drawing: 334's speech bubble 2割 (now 20%), and a half-folded pennant in
348 with two broken strokes, no readable letter.

## Images

| # | Japanese | What | English (draft) |
|---|---|---|---|
| 84, 408 | ヘキサムーン・ガーディアンズ | title screens, small kana over the English logo | the logo already reads Hexamoon Guardians: keep or drop the kana |
| 88 | 大地 ミューズ ディアナ アルテミス ルーン セレン カグヤ 睦 台場 葦浦 岩馬 八木 シン ウラニア イシュタル ジ… | dialogue name-plate atlas (also NEW GAME, OPTION) | names, per glossary |
| 90 | 今、俺の身体は純色の鋼となって―――。 / 今、俺のこころは痛み畏れぬ血潮となって / 今、俺はお前と共にあるのだ――― / ドルガイヤー | full-screen narration card | narration |
| 3, 137 | 学校法人 月乃葉學園 | school gate nameplate (two lights) | Tsukinoha Academy |
| 209-212, 214, 231, 247, 260, 267 | ３月１０日（月）… ４月１６日（水）, 試験当日 | date cards | March 10 (Mon)…, Exam Day |
| 1265-1274 | 第01話-第10話 titles (アコレイド, 敵はプリンセス, 鉄鋼蒼鬼の挑戦, 決死の鉄鋼魔戦陣, 暴け！鉄鋼傀儡の正体, 海の敵を叩け！, 集結！6体のガーディアン, さらば月乃葉学園！, 裏切りの相剋, 鉄鋼魔龍) | episode title cards | Episode 1-10 titles |
| 945, 946, 1009-1011, 1194, 1196, 1205 | 食堂、夕方 · ザグレウスＢ · 学校廊下、夜 · 家庭科教室(、夜) · カグヤの部屋 · セレンの部屋 · 八木旅館 廊下、夕方 | location and name captions | location names |
| 771, 776, 778, 779, 782 | 葦浦の部屋夜 · 寮玄関朝 · ペット ショップ · 寮玄関夕方 · 学校屋上夕方 | white-on-black place cards (likely placeholders; check whether shown) | place names |
| 1212, 1214, 1215 | ６月/７月/８月 まんげつ | moon-phase calendars with handwritten notes | June…, full moon |
| 323 | ５月 まんげつ | May calendar, handwritten note | May, full moon |
| 1253 | Fileから | UI label sprite | From File |
| 190 | 6号線門井入り口より中継 (reading uncertain) | TV news caption | Live from Route 6… |
| 268, 273 | 大歓迎会 ミューズ＆ディアナ様 | party banner | Welcome, Muse & Diana-sama (様 is for both guests) |
| 324, 326 | きっさてん / げき / ふりまっけ / おばけやしき / わなげ / しゃてき / たこやきや · ついに… | chalkboard list of festival stalls | stall names |
| 381 | 月月火火木金金 / でも・・・ / ＯＸが・・・ | text over the moon | card text |
| 764, 766 | 只今!鋭意製作中!!! · ヘキサムーン ガーディアンズ 今冬発売予定!!! | promo cards (Tokyo Game Show '99; check whether shown) | promo text |
| 780, 805 | 男子浴場 · 女子浴場 | door plates | Boys' / Girls' Bath |
| 587, 590-592, 639, 1205 | 八木旅館 | inn signs and noren | Yagi Inn |
| 618, 622, 616 | 男 / 女 | bath curtains | Men / Women |
| 332, 334, 335, 661 | 月の葉サンモール商(店街) | shopping arcade arch | Tsukinoha Sun Mall |
| 251 | 通行(止) | paper sign on a door | No Entry |
| 348 | 祭 | festival booth sign | Festival |
| 545 | 更(衣室) | changing booth sign | Changing Room |
| 960, 1044 | ホータイ · ガンマへ あばよ | bandage roll label, note tied to a bat | Bandage · So long, Gamma |
| 355 | (寮)内…新婚… | headline of the extra edition, sideways and cut off by the edge (found in phase 8; the words are in 4040's script) | NEWLYWEDS!? |
| 1036 | グニ… (uncertain) | orange sound effect beside a headlock (found in phase 8) | SQUISH |
| 233 | 月乃葉學園 | the gate nameplate, small, behind the crowd (found in phase 8; one line fits) | TSUKINOHA |
| 577, 803 | 男 | Daichi's calligraphy poster (his "I'm a man!") | MAN |
| 615, 623 | 月光… | half-visible calligraphy scroll | kept |
| 641, 646, 651, 659 | ド (uncertain) | red mark in a gag cel | kept |

Background lettering too small to read (classroom notice boards 154, 234, 252, 253, 432, 433, 770; ice-cream
shop menu 466; bus plate 588; banners 1038; booklet 1113; shop fronts 332, 334, 335, 661): no legible Japanese to translate.

Second reading, phase 8: codex listed every cell with Japanese on the survey's sheets, by itself. Everything it named is in
the table or was looked at up close and holds no letters; rows 233, 355 and 1036 came out of that and of the QA tour.

English already (leave): NOW LOADING (100, 272), GAME OVER (1192), logos, sound-effect "Z" and "Fua", shop and
arcade signs, DIARY, W・C.

## Pictures inside records

Survey of 2026-12-28 (`tools/gfx_nested.py`): the battle maps (sections 3 to 5) and record 3579 hold more pictures as ike
streams inside them. The numbers are that tool's, and `gfx/*` names them `nNNNN`. All redrawn in phase 7.

| Pictures | Japanese | English, and where its words are |
|---|---|---|
| n0030 | battle commands, stat labels, damage types, two prompts, "unavailable" | `gfx/battle.txt` (`face`), `tools/gfx_battle.py` |
| n0031 | about 40 attack names | `gfx/battle.txt` (`attack`) |
| n0032 | unit name plates | `gfx/battle.txt` (`unit`) |
| n8146..n8183 | ending credits (CAST, STAFF and SPECIAL THANKS were English) | `gfx/credits.txt`, `tools/gfx_credits.py` |
| copies of record 88 | dialogue name plates inside the battle maps | the record's redraw, written over every copy |
| n1111, n1113, n1115, n1117, n1119, n1121, n1123, n1125, n1127 | kept: developers' stand-in portraits (丁稚 watermark, a name, a mood) | D19 |

## Movies

All 61 distinct movies viewed (one frame every 2 s); both discs' copies of the shared ones are the same file.

| Movie | Time | Japanese | What |
|---|---|---|---|
| disc 2 `BTL2/MOV00021` | 32-35 s | 絶 闘 魔 戦 龍 神 斬 (one brush kanji per frame group, frames 484-525 at 15 fps) | attack name; match the in-game spelling |
| disc 1 `ADV/MOV99999` | 38-46 s | ヘキサムーン・ガーディアンズ over the English logo | title card, as image 84 |

Other lettering is English or decorative (computer screens, company logos).

The brush kanji of MOV00021 are spoken as they appear and stay as art under the subtitles "Final Demon Battle..." and "Dragon
God Slash!". The kana line of MOV99999 repeats the English logo above it (decisions.md D12).

### Speech

`movies.tsv` (this folder) lists all 61 movies: discs, speech, number of spoken lines, and every place a scene plays them,
read from the code by `tools/movies.py`. `script/movies.tsv` holds the 60 spoken lines of the 21 voiced ones: id, start and
end in seconds, speaker (read off the frames), how sure the hearing is, Japanese, English, and the evidence where it was
in doubt. The story-pass chapters show each line where its movie plays. Source: `tools/transcribe.py` (two speech models over the whole movies, one again on
10 s windows), then short crops of every doubtful spot. All 61 movies were transcribed; the others hold music, effects
and wordless shouts only. "ご視聴ありがとうございました", "お疲れ様でした" and "ごめん" are the models' inventions in silence. The nine
doubtful lines were heard again on five crops each by both models (`tools/transcribe.py cues`): eight are sure now
("Mutsumi!" in MOV00103 had been placed 12 s early). Two rows are "likely", with their evidence: "Boson Charge!", an attack
name the script never spells, and a garbled shout of "Daichi!" at 18 s in MOV00103, which had been marked sure.
Start and end are measured on the voice parted from the music (`tools/voice_times.py`), to about 0.1 s; the shouts and
music next to a line were told apart by hearing short crops and by the mouths on screen. The speech models' own times,
used before, were rounded to seconds or to the start of a window: 40 of the 60 lines came up more than 0.25 s early, one
by 6.9 s. A line stays 0.2 to 0.4 s after the voice, at least 1 s, and leaves before the movie's last three frames, which are
black on screen. The movies need no offset: 10 sectors a frame from the first sector on, voice and picture in one stream.
Putting the subtitles on screen is phase 7 (`docs/status.md`).

The executable holds no TIM images.
