# Bugs

## English 1.0 playtests

BIN SHA-1 `cee140f444534213c8e3822cbe3f88f08cc5ddc5`. The CUE hash in a session names the track description only.
Four playtester agents sampled the 34 story chapters, side scripts and system text on this disc, 2026-12-29, from fresh
states in PCSX-Redux. Each session starts at step 0000 under `work/playtest/final/`. Warps can keep the parent scene's
gate background and default flags. These samples test dialogue and controls, not continuity across chapters.

| Chapter | Session | Last step | Observed |
|---|---|---|---|
| 01 | a010 | 0002 | Gatekeeper talks about priests |
| 02 | a040 | 0002 | Masa, then a woman with a baby |
| 03 | a090 | 0002 | Statue hall, "Who's there!" |
| 04 | a210 | 0006 | Save slots opened, man greets Ales |
| 05 | a310-talk | 0001 | Ales reaches Sea Arc, scarred man greets him |
| 06 | a440 | 0006 | Sandstorm, Ales turns back |
| 07 | a540 | 0002 | Flare speaks of Windy |
| 08 | b010 | 0004 | Map opened and closed, walked to the airfield |
| 09 | b020 | 0002 | Man in tie introduces himself |
| 10 | b050 | 0010 | Gear list aligned, Seven-Five marked |
| 11 | b060 | 0003 | Kasumi puzzles over the advice |
| 12 | b090 | 0003 | Watts asked about gold and jewels |
| 13 | b120 | 0003 | Old woman's goddess story, burial chamber |
| 14 | b160 | 0007 | Sui's opening movie, ambush talk with Lalaila |
| 15 | b220 | 0005 | Fisherman questions Kasumi near Lake Marine |
| 16 | tomb | 0003 | Ai startles Kasumi in the cemetery |
| 17 | b430 | 0003 | Argerich finds Kasumi in the ruined hall |
| 18 | b465 | 0003 | Kasumi explains nature worship to Ai |
| 19 | b470 | 0002 | Tourist tells the mural legend |
| 20 | b500 | 0003 | Log opened and closed, back in the field |
| 21 | c010 | 0002 | Sui and Nene discuss the key |
| 22 | c030 | 0002 | Ina flirts, Sui stops him |
| 23 | c080 | 0002 | Walked to City Region, Ii greets |
| 24 | c100 | 0003 | Walked to City Region, Ii talks |
| 25 | c180 | 0002 | Ii explains the three daggers |
| 26 | c210 | 0002 | Girl questions Sui's outfit |
| 27 | c240 | 0005 | System opened and closed |
| 28 | c330 | 0002 | Dinner talk with Tatsuta |
| 29 | c350 | 0002 | Fork in the mine |
| 30 | c580 | 0003 | Log opened and closed, Lalaila reunion |
| 31 | c620 | 0002 | Tiger Gate soldier's three pages |
| 32 | c750 | 0002 | Girl's courtyard talk |
| 33 | c860 | 0003 | System opened and closed, Holy Land of Uu |
| 34 | c970 | 0002 | Uu's mission talk |
| 35 | heisi | 0002 | One line, then the warp diagnostic below |
| 36 | menu_option | 0003 | Item set to English, exit to the title menu |

## Found by the first round on the new font, fixed before this disc

- [x] Letter "i" bolder than its neighbours, "t" and "f" joined to the next letter: redrawn in `fonts/dialogue.txt`.
- [x] Movie captions left the Japanese visible for up to 10 frames at their edges: retimed frame by frame.
- [x] MOV36 (Sui's opening) dropped a third of its frames, and could show a broken one, while a caption was up. Older builds
  had it too. The caption is now drawn once per frame buffer (`docs/re/insert.md`, "Movie captions").
- [x] Caption letter "j" lost its hook and left a gap: `tools/movie.py`.
- [x] B050 gear list: the last two rows stood 7 pixels left of the others.
- [x] 18 pages ended in a stray word: `tools/wrap.py` moves a few words along.

## Closed: the original game does the same, or only a warp shows it

- [x] A row of coloured dots on the top edge after opening the message log. Same presses, same row on the Japanese disc.
- [x] The area map's frame does not move with Right (b010). Same on the Japanese disc.
- [x] heisi, "RET_STACK UNDER FLOW". Direct entry bypasses the caller. The Japanese disc shows it too. In play (c580) the
  soldier's line is followed by Sui's. The fatal-error screen draws letters on opaque cells, so wide ones overlap there; no
  other window does.
- [x] b205, "ADV:NOT FOUND IDO". Direct entry skips the movement ID, on the Japanese disc too. `tools/debug/tombstone.lua` after
  `warp.lua` enters the conversation (session `tomb`).
