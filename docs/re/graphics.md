# Graphics-text survey

Method (2026-12-28): every TIM in `CD.IMG` rendered (`tools/tim.py`) and read on thumbnail sheets
(`tools/gallery.py`); every `.STR` movie sampled at 1 frame/s. Thumbnails can hide very small lettering, so phase 8
re-checks in game. D5: translate all of it.

## Images to redraw
| File(s) | Japanese content |
|---|---|
| `SYS256.256` | system menu: 主人公変更, オプション, ロード, キャンセル, セーブ |
| `SAVEREGN.TIO` | about 60 place names for the save screen (256x1024 strip) |
| `ITEM.GTZ` | button help: アイテムを使用する / キャンセル |
| `SUJIGAME.TIO` | puzzle button help: 決定 / キャンセル / 入力終了 |
| `KANABASE.TIO` | password screen: 私とはなに？ and the kana grid (needs an engine change) |
| `KANA.TIO`, `KANAFONT.GTZ` | cursor/entry glyphs of the same screen (削除, 決定) |
| `A010B.BGG` | card あれから3日... |
| `A140C`, `A170C`, `A410B`, `A420B`, `A540B`, `A620B` `.BGG` | temple name cards (Flame, Water, Sand x2, Wind, Mother Heart) |
| `C070B.BGG` | card ジーナ=イー城 |
| `C490D.BGG` | card 虎牢関 with reading ころうかん |
| `G0005B.EVC` | 西暦2000年 南ヨーロッパ地方 |
| `TITLE64K`, `TITOP64K`, `LOAD64K`, `SAVE64K`, `OPT64K` `.64K` | logo subtitle エクソダスギルティー under "EXODUS Guilty": the logo already has the English name, so the kana subtitle may be painted out (D5) |
| `FBGLOGO`, `FBGURL`, `FLOGO` `.BGG` | Abel card 制作・著作 |
| `S01_*`-`S22_*` `.STF` (72 files) | staff credits: headings and names (D3: English; romanise names) |

English redraws: `tools/gfx.py` draws them from the original disc and `gfx/text.tsv` (file, kind, English), so no game
art is in the repo. `python -X utf8 tools/gfx.py [NAME ..]` writes previews to `work/gfx/en/` and `work/gfx/pair/`;
`--check` fails if a file of the two tables above or a captioned movie has no English or ruling.

Redrawn, but no screen shows them (phase 8), so no tour has a shot: `SYS256.256` (its loader 0x80036E88 has no caller),
`KANA.TIO` and `SUJIGAME.TIO` (named only in the file index, not by code or scripts), and the button help inside `ITEM.GTZ` (the
item screen draws only the icons and the frame, the same on both discs). Every other redraw is on a sheet of `tools/qa_tour.py`.

## Unused, kept as they are
Checked in phase 6: only `START.SBN`, a debug menu normal play can't reach, names the `G0001*` files.
| File(s) | Why |
|---|---|
| `G0001`, `G0001B`, `G0001C` `.EVC` | text screens of the 1998 alpha build (Abel's demo notes); each named once by a script, likely a debug script |
| `G0003`, `G0020` `.EVC`, `G0003B.WIZ` | handwritten placeholder notes; `G0003`/`G0020` named by no script |

## Already English
Title menu, Option screen, save/load screen, item screen header, map view header, hunter rank cards
(`E0100`-`E0140`), character cards, loading screen.

## Burned into movies (Japanese subtitles in the video frames)
| Movie | Content (sample) |
|---|---|
| `MOV03` | chant and attack name (天上に燃えさかる炎の精霊よ、 コズミック・フレイム!) |
| `MOV08` | chant and attack name (大地よ 裂けよ、 ... ジャイアント・クエイク!!) |
| `MOV14` | chant and attack names (舞い上がれ、天の翼..., 風神暗極破!, 覇王! 妖裂斬!) |
| `MOV18` | dialogue (Lilinu and Zazan, 4 lines) |
| `MOV36` | prologue narration, several screens of text |
| `MOV43` | chant and attack names (大地の精霊たちよ...) |

`MOV00` is a "Movie #00" placeholder. No Japanese seen in the other movies or `FLY.STR`.

Every caption with its start and end time and its English is in `gfx/movies.tsv` (`|` = new row).
The captions are drawn at run time (`docs/re/insert.md`), so the patch contains no movie footage.
`tools/probes/movie_voice.py` decoded the 29 XA tracks. Voice detection (`tools/probes/movie_speech.py`) and
Whisper medium found no intelligible speech in any of them (only its stock "thanks for watching"). Nobody has
listened to them, so speech under music is not ruled out.

## Scenery
Background art has no Japanese signs seen at thumbnail size.
