# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool, not started. No build yet.
- **Done:** Phase 0 (setup) and phase 1 (recon, 2026-12-28): notes in `docs/re/` (start at its README);
  `tools/recon_check.py` proves the `CD.IMG` index, `!SD!` decompression and script parsing on the whole disc.
- **Next:** Phase 2. Facts that help:
  - `python -X utf8 tools/cdimg.py extract work/files`, then decompress with `tools/sdlz.py` (`work/` is not in git).
  - Scripts name their resources in the names pool; `.SBN` names (`A010`, `A_START`, `A_MAIN`, ...) are the scene
    ids a warp needs. Script interpreters: 0x80023FFC and 0x80024214 (`docs/re/script.md`). Find the routine that
    loads a script by name, or the save format's scene field.
  - Route to first dialogue from a cold boot: title (frame 2100), down, circle (New Game), character card
    (+700, circle), "start this era" (circle), Start to skip the movie. Savestates from those points can be remade
    with `emu.py --state-out`.
- **Later phases, found now:** movies carry burned-in Japanese captions (`docs/re/graphics.md`); the password
  puzzle needs a Latin keyboard and new answers; dialogue needs a half-width font hook at 0x80029258; official
  English item names are already in the EXE (use them in the glossary).
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Default taken: movie captions are in scope (D5); how to draw them
  (re-encoded video or run-time overlay) gets decided in phase 5.
