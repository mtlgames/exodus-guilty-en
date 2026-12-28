# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator: not started. Phase 7 passed (`python -X utf8 tools/insert_check.py`), and the
  findings of its review are fixed (4 Important: a word split across records, weak disc comparison, no write audit, no
  English width gate; 2 Minor: book title indent, screen probes on Japanese addresses).
- **Build:** `python -X utf8 tools/build.py` makes the English disc: scripts, 233 EXE strings, 96 redrawn images, 24 movie captions,
  8-letter passwords (`docs/re/insert.md`). `docs/polish.md` has no open line.
- **Earlier:** phases 0-6 passed. See `docs/re/README.md`, `docs/re/debug.md`, `docs/re/script.md`, `docs/re/text-renderer.md`.
- **Next (phase 8):** tour the English disc with the debug tool, contact sheets, visual QA by codex, `qa_gate.py`. Tools ready:
  `tools/screens.py` (menus), `tools/debug/movies.py` (captions), `tools/debug/regen.py --rom build/exodus_en.cue --var ANY_SIZE=true
  --out work/qa/regen-en` (all scenes). Look at in play:
  - board puzzle squares (B468, B469), rank hint C990_0078, split-screen call B050_0046, book title box B010_0021/0022;
  - sentence pieces printed in a row (HEISI_0004-0007, C330_0152-0158, C490_0171-0178, C570_0143-C600_0143, C690_0169/0170);
  - long pages A010_0033-0042, A040_0090/0091, A310_0052, A330_0082;
  - credits images, whose width and x changed in their header (centred at 479).
- **Text printed in a row:** records without `\c` share rows with the next one. `tools/fit.py` (in the phase-7 check)
  fails a split word; fix it with `\n` in the English, as C580_0144/0145, C600_0146 and C697_0162 have.
- **Changing English from here on:** `tools/repl.py F.tsv` (id, old, new), then `tools/consistency.py`. The phase-6 check then fails for
  the chapter you touched, because a story report counts only for the exact text it read: `tools/batches.py chapters`, `tools/review.py story`
  (reads only the changed chapters), `tools/polish.py`, then `tools/translate_check.py`. Collect edits first, so each chapter is read
  once. An answer whose Assessment doesn't open with `ok - all N entries` or `issue - all N entries` is no review: `review.py` exits 1
  and asks again on the next run. Findings to a fix list: `tools/review_fixes.py REPORT --show --out F.tsv`.
- **Open bugs:** none known.
- **Not verified:** movie audio (nobody can listen; `docs/re/graphics.md`), real hardware.
- **Waiting on the user:** nothing blocking.
