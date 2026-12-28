# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Text extraction, not started.
- **Done:** Phase 3 (2026-12-28). `python -X utf8 tools/build.py --identity` regenerated all 310 compressed files,
  2,087 archive entries and the EXE index. All 469,983,696 disc bytes matched. The rebuilt Japanese disc
  reached the title menu from cold boot (`work/qa/smoke/final.png`). See `docs/re/container.md`.
- **Earlier:** Phase 0 (setup), 1 (recon, start at `docs/re/README.md`) and 2 (debug tool, 2026-12-28).
  `python -X utf8 tools/debug/regen.py` warps to all 273 scripts and 9 menus from a cold boot (proof shots and
  states in `work/states/scenes/`) and boots two edited saves. String viewer and save editor: `docs/re/debug.md`.
- **Next:** Phase 4. Extract the script and other text ranges in `docs/re/script.md` to `script/`.
  Test byte-exact decode/encode and complete coverage. The build leaves `work/disc/tree` untouched.
- **Later phases, found now:** movies carry burned-in Japanese captions (`docs/re/graphics.md`); the password
  puzzle needs a Latin keyboard and new answers; dialogue needs a half-width font hook at 0x80029258; official
  English item names are already in the EXE (use them in the glossary).
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Default taken: movie captions are in scope (D5); how to draw them
  (re-encoded video or run-time overlay) gets decided in phase 5.
