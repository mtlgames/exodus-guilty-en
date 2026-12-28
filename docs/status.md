# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release: not started. Phase 8 passed (`python -X utf8 tools/qa_check.py`): every string, menu, picture, movie
  caption and scene of the English disc was shown in the emulator, checked by machine and read by codex.
- **Build:** `python -X utf8 tools/build.py` makes the English disc (byte-identical each time): scripts, 233 EXE strings, 96 redrawn
  images, 24 movie captions, 8-letter passwords, 6-row message log (`docs/re/insert.md`). `docs/polish.md` has no open line.
- **Earlier:** phases 0-7 passed. RE notes: `docs/re/README.md`.
- **Next (phase 9):** `tools/release.py` from the skill's `assets/release.py` (its QA gates: `tools/qa_check.py`, `tools/insert_check.py`,
  `tools/translate_check.py`), agent playtests of every chapter on the release candidate (reports to `docs/bugs.md`), 4 page
  screenshots in `docs/screenshots/`, README with the base disc hashes, xdelta patch re-applied and compared, zip. Stop at the verified
  zip: publishing is the user's.
- **After any text or code change:** `tools/repl.py F.tsv` (id, old, new) for English, `tools/consistency.py`, `tools/batches.py chapters`,
  `tools/review.py story` (reads only changed chapters), `tools/polish.py`, `tools/translate_check.py`; then `tools/build.py`,
  `tools/qa_tour.py` (replays only changed scripts; a change to the program or to `tools/viewer.py`, `tools/wrap.py`, `tools/fit.py` replays all,
  ~10-25 min), review of the changed sheets (commands in the header of `tools/qa_tour.py`), `tools/insert_check.py`, `tools/qa_check.py`.
  Don't build while a tour runs: they share `build/exodus_en.bin`.
- **Visual review:** `docs/visual-qa-brief.md` lists what is not a bug, each compared with the Japanese. A flag that stays after a re-read
  gets a line with its reason in `work/qa/verdicts/rulings.tsv`.
- **Text printed in a row:** records without `\c` share rows with the next one. `tools/fit.py` (in the phase-7 check)
  fails a split word; fix it with `\n` in the English, as C580_0144/0145, C600_0146 and C697_0162 have.
- **Open bugs:** none known.
- **Not verified:** movie audio (nobody can listen; `docs/re/graphics.md`), real hardware, a playthrough from start to end (phase 9).
- **Waiting on the user:** nothing blocking.
