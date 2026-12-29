# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release 1.0 published on 2026-12-29 (D20): https://github.com/mtlgames/exodus-guilty-en/releases/tag/v1.0
- **Release check:** `python -X utf8 tools/release.py --version 1.0 --force` exited 0. The xdelta applied to a clean dump
  reproduced the English BIN byte for byte. The patch audit passed. The ZIP holds the patch and README only.
- **Files:** `release/Exodus_Guilty_EN_v1.0.zip` (3,387,940 bytes, SHA-1 `c03398d8ed5e33412b1a36585efbf91778e76b00`), its xdelta
  `eb27ea750d65b2248e383fe5c097c47ab13bc70d`, made from the BIN with SHA-1 `cee140f444534213c8e3822cbe3f88f08cc5ddc5`.
- **QA of v1.0:** Cold boot passed. All 757 visual sheets and 36 story reviews passed, 0 scenes to re-tour. The tour showed 3,520 of
  3,531 strings. Ten answers are compared with input and one slot is unused (`docs/text_unshown.tsv`). Playtesters sampled
  all 36 sections on this disc (`docs/bugs.md`, also what the first round found and how it was fixed).
- **Disk cleaned after the release** (`clean.py`): `build/`, the emulator, armips, xdelta3 and most of `work/` are gone, with the
  playtest sessions named in `docs/bugs.md`. Before the next work: refetch the tools (`AGENTS.md`, Paths), unpack the disc
  (`AGENTS.md`, Unpack), build. Review records, scene states and saves are still in `work/`.
- **Build:** `python -X utf8 tools/build.py` makes the English disc (byte-identical each time): scripts, 233 EXE strings, 96 redrawn
  images, 24 movie captions, 8-letter passwords, 6-row message log (`docs/re/insert.md`). `docs/polish.md` has no open line.
- **Next:** Bug reports (`gh issue list --label bug`), then a v1.1 with a new version number. RE notes in `docs/re/README.md`.
- **After any text or code change:** `tools/repl.py F.tsv` (id, old, new) for English, `tools/consistency.py`, `tools/batches.py chapters`,
  `tools/review.py story` (reads only changed chapters), `tools/polish.py`, `tools/translate_check.py`; then `tools/build.py`,
  `tools/qa_tour.py` (replays only changed scripts; a change to the program or to `tools/viewer.py`, `tools/wrap.py`, `tools/fit.py` replays all,
  ~10-25 min), review of the changed sheets (commands in the header of `tools/qa_tour.py`), `tools/insert_check.py`, `tools/qa_check.py`.
  After a change to the movie captions, compare the frames shown too (`tools/probes/movie_frames.lua`): stills miss dropped frames.
  Don't build while a tour runs: they share `build/exodus_en.bin`.
- **Visual review:** `docs/visual-qa-brief.md` lists what is not a bug, each compared with the Japanese. A flag that stays after a re-read
  gets a line with its reason in `work/qa/verdicts/rulings.tsv`.
- **Text printed in a row:** records without `\c` share rows with the next one. `tools/fit.py` (in the phase-7 check)
  fails a split word; fix it with `\n` in the English, as C580_0144/0145, C600_0146 and C697_0162 have.
- **Open bugs:** none known.
- **Not verified:** movie audio by ear (`docs/re/graphics.md`), real hardware, every possible branch or a continuous playthrough.
- **Waiting on the user:** nothing blocking.
