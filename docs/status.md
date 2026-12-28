# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate. Batches and graphics work have not started.
- **Done:** Phase 5 (2026-12-28). `python -X utf8 tools/marker_check.py` passed. It builds the marker disc,
  cold-boots the title, tours the measured layouts, verifies the keyboard and card, and runs boxes.py.
  22,536 marker slots, 23 groups, zero width problems. Shots in `work/qa/boxes/`, limits in `docs/boxes.tsv`.
  The BIN in build/ is a diagnostic build. Default build and --identity still reproduce the Japanese disc.
- **Earlier:** Phases 0–4 passed. See `docs/re/README.md`, `docs/re/debug.md` and `docs/re/script.md`.
  The 273 scripts have 23,573 slots and 3,339 owners. The EXE has 233 strings including 40 official item names.
- **Next:** Prepare the glossary, wrapping, batch tools and briefs before dispatch. Use the native ASCII font,
  50 columns × 3 rows for dialogue. Books allow ten lines but only 240 glyphs total. See `docs/re/text-renderer.md`.
  Preserve the save lookup aliases, fixed copies and item substitutions. Keep comparison keys out of prose batches.
  Coordinate the four riddles with `tools/markers.py` and the keyboard graphics. Follow `docs/re/graphics.md`
  for survey rows and the planned runtime movie captions. Use codex for independent review and story checks.
- **Open bugs:** No blocking marker defects. Recheck old Japanese saves, long backlog scrolling, actual English
  load sizes and all graphics in later QA. The tour samples layouts, not all strings. Movie speech needs review.
- **Waiting on the user:** nothing blocking.
