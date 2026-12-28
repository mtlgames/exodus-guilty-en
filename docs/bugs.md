# Bugs

## English 1.0 playtests

BIN SHA-1 `7a4e00aec975cf07ca54604f25aee7f222d40215`. The CUE hash below identifies the track description only.
Three Codex playtesters sampled the 34 story chapters, side scripts and system text from fresh states in PCSX-Redux.
Each session starts at step 0000 under `work/playtest/`. Warps can retain the parent scene's gate background and
default flags. These samples test dialogue and controls, not continuity across chapters.

| Chapter | Session | Last step | Observed |
|---|---|---|---|
| 01 | a010 | 0003 | Gatekeeper discusses Flare |
| 02 | a040 | 0003 | Ales brings water |
| 03 | a090 | 0003 | Destruction of Plen Arc |
| 04 | a210 | 0006 | Six-row log and memory card save slots |
| 05 | a310 | 0006 | Change Hero shows Ales |
| 06 | a440 | 0006 | Forest dialogue and volume help |
| 07 | a540 | 0003 | Floating Temple of Wind |
| 08 | b010 | 0005 | Opened and closed airfield map |
| 09 | b020 | 0003 | Kasumi's cover story |
| 10 | b050 | 0004 | Reina comments on the luggage |
| 11 | b060 | 0006 | Empty inventory, map and load slots |
| 12 | b090 | 0003 | Work Team 1 announcement |
| 13 | b120 | 0003 | Burial chamber behind mural |
| 14 | b160 | 0005 | Change Hero shows Kasumi |
| 15 | b220 | 0003 | Missing map and empty inventory |
| 16 | tomb | 0003 | Kasumi reads the tombstone |
| 17 | b430 | 0003 | Ai and the current |
| 18 | b465 | 0003 | Ai challenges the grave robber |
| 19 | b470 | 0003 | Tourist describes Mount Gina Ii |
| 20 | b500 | 0003 | Kasumi answers Ai |
| 21 | c010 | 0003 | Sui explains herself to Nene |
| 22 | c030 | 0003 | Ina asks about flowers |
| 23 | c080 | 0003 | Farewell to City Guild |
| 24 | c100 | 0003 | Sui describes devastation, opened System |
| 25 | c180 | 0003 | Ii offers an oracle |
| 26 | c210 | 0003 | Sui hesitates over her name |
| 27 | c240 | 0003 | Red sea legend |
| 28 | c330 | 0003 | Tatsuta compliments Lalaila |
| 29 | c350 | 0003 | Empty inventory prompt |
| 30 | c580 | 0003 | Soldier and Sui in log, returned to field |
| 31 | c620 | 0003 | Missing map prompt |
| 32 | c750 | 0003 | Titi feels a chill |
| 33 | c860 | 0004 | Opened and closed System |
| 34 | c970 | 0003 | Uu explains the tremors |
| 35 | heisi | 0004 | Soldier line, checked return in c580 |
| 36 | menu_option | 0005 | Switched Item to English and exited to title |

## 2026-12-29 playtest - exodus_en.cue sha1 49abb47315b3
Evidence: `work/playtest/heisi-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] step 0001 — Soldier's Voice, "RET_STACK UNDER FLOW". Direct entry bypasses the caller. The Japanese disc showed the identical diagnostic after Circle (`jp-heisi/0001.png`). In `c580/0002.png` the same soldier line is followed by Sui's next line. Closed as a warp artifact.

## 2026-12-29 playtest - exodus_en.cue sha1 49abb47315b3
Evidence: `work/playtest/b205-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] steps 0000–0002 — Foreigners' Cemetery, "ADV:NOT FOUND IDO". Direct entry skips the movement ID. The original disc stayed on the same diagnostic after Circle and Cross (`jp-b205/0002.png`). Adding `--script tools/debug/tombstone.lua` after `warp.lua` for b205 enters the conversation at B205_0076. Session `tomb` advanced through the Hebrew inscription. Closed as a warp artifact.
