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

## Probably unused, confirm before redrawing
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
| `MOV03` | attack name (ヒステリック・フレア) |
| `MOV08` | attack name |
| `MOV14` | chant and attack names (舞い上がれ、天の翼..., 風神暗極破!, 覇王! 妖裂斬!) |
| `MOV18` | dialogue (Lilinu and Zazan, 4 lines) |
| `MOV36` | prologue narration, several screens of text |
| `MOV43` | chant and attack names (大地の精霊たちよ...) |

`MOV00` is a "Movie #00" placeholder. No Japanese seen in the other movies or `FLY.STR`.

Redrawing means re-encoding frames (`references/platform-ps1.md` FMV notes); a re-encoded movie inside the patch
carries the game's footage, which `patchaudit.py` limits. Cheaper: draw the English over the movie at run time.
Decide in phase 5. Voice: the movies carry XA audio; not yet transcribed, so spoken lines without a burned-in
caption are **not surveyed** (listen in phase 5 and subtitle per `references/translation.md` §Voiced FMV).

## Scenery
Background art has no Japanese signs seen at thumbnail size.
