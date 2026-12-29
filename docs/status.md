# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release 1.0 built and verified locally on 2026-12-29. All phases passed. Nothing published.
- **Release check:** `python -X utf8 tools/release.py --version 1.0 --force` exited 0. The xdelta applied to a clean dump
  reproduced the English BIN byte for byte. The patch audit passed. The ZIP holds the patch and README only.
- **Files:** `release/Exodus_Guilty_EN_v1.0.zip` (3,383,585 bytes, SHA-1 `0cf49d8f069b02d7b47a2dfa8ee930fb4aa2fba1`),
  made from the v1.0 disc (BIN SHA-1 `7a4e00aec975cf07ca54604f25aee7f222d40215`). `release/` and `build/` stay local.
- **QA of v1.0:** Cold boot passed. All 755 visual sheets and 36 story reviews passed, 0 scenes to re-tour. The tour showed 3,520 of
  3,531 strings. Ten answers are compared with input and one slot is unused (`docs/text_unshown.tsv`). Playtesters sampled
  all 36 sections on this disc. Both diagnostics from direct warps also occurred on the original disc (`docs/bugs.md`).
- **Since v1.0 (not in the ZIP):** a new proportional text font for everything the game prints (D19, `docs/re/text-renderer.md`), a
  wider item window, titles and menu rows centred by pixel. `build/exodus_en.bin` is now this disc, SHA-1
  `43a4f3b1ea66a08a80738b57e3521979bedcf95d`. Phase 5, 7 and 8 checks exit 0 on it: 757 sheets, 3,520 strings, 282 scenes, every
  dialogue and book page compared letter by letter. A new release needs a new version number and chapter playtests on this disc.
- **Build:** `python -X utf8 tools/build.py` makes the English disc (byte-identical each time): scripts, 233 EXE strings, 96 redrawn
  images, 24 movie captions, 8-letter passwords, 6-row message log (`docs/re/insert.md`). `docs/polish.md` has no open line.
- **Next:** The user looks at the new font; then a v1.1 if they want one. No outstanding phase. Publishing remains the owner's decision. RE notes in `docs/re/README.md`.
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
- **Not verified:** movie audio by ear (`docs/re/graphics.md`), real hardware, every possible branch or a continuous playthrough.
- **Waiting on the user:** nothing blocking.
