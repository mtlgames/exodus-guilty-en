# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build, not started.
- **Done:** Phase 4 (2026-12-28). `python -X utf8 tools/extract.py --check` passed against a fresh unpack.
  All 23,573 script slots (3,339 unique), 233 EXE strings, 70 symbols and two fixed maps round-trip.
  All 30,036 script references resolve. See `docs/re/script.md` for IDs, aliases, inline choice and password
  tables, official item pairs and the limits of the static checks. No English inserted yet.
- **Earlier:** Phase 3 identity build matched all 469,983,696 bytes and passed cold-boot smoke
  (`work/qa/smoke/final.png`). Phase 0 (setup), 1 (recon, start at `docs/re/README.md`) and 2 (debug tool).
  `python -X utf8 tools/debug/regen.py` warps to all 273 scripts and 9 menus from a cold boot (proof shots and
  states in `work/states/scenes/`) and boots two edited saves. String viewer and save editor: `docs/re/debug.md`.
- **Next:** Phase 5. Measure load buffers and boxes, test a narrow font at 0x80029258, build per-slot
  markers, then prove every group with cold-boot shots and the width gate. Handle password keys together
  with the keyboard. EXE 0x29C8 has three fixed-length copies. Keep `build.py --identity` unedited in effect.
- **Later:** Use the EXE's 40 official item names in the glossary. See `docs/re/graphics.md` for movie captions.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Default taken: movie captions are in scope (D5); how to draw them
  (re-encoded video or run-time overlay) gets decided in phase 5.
