# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build, not started. No build yet.
- **Done:** Phase 0 (setup), 1 (recon: `docs/re/`, start at its README) and 2 (debug tool, 2026-12-28):
  `python -X utf8 tools/debug/regen.py` warps to all 273 scripts and 9 menus from a cold boot (proof shots and
  states in `work/states/scenes/`) and boots two edited saves. String viewer and save editor: `docs/re/debug.md`.
- **Next:** Phase 3: `tools/build.py` unpacks and repacks the disc with no edits, byte-identical, as a test
  (`python -X utf8 tools/check_rom.py` first; unpack command in AGENTS.md).
- **Later phases, found now:** movies carry burned-in Japanese captions (`docs/re/graphics.md`); the password
  puzzle needs a Latin keyboard and new answers; dialogue needs a half-width font hook at 0x80029258; official
  English item names are already in the EXE (use them in the glossary).
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Default taken: movie captions are in scope (D5); how to draw them
  (re-encoded video or run-time overlay) gets decided in phase 5.
