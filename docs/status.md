# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check: not started. Phase 6 passed (`python -X utf8 tools/translate_check.py`).
- **Done in phase 6:** English for the 273 scripts and the EXE (in `script/`, checked by `tools/batches.py lint`), glossary, synopsis, scene
  notes (`docs/story/`), 96 redrawn images and 7 kept as they are (`tools/gfx.py`, `gfx/text.tsv`), 24 movie captions (`gfx/movies.tsv`),
  all 27 line reviews and the 36-chapter story pass by codex, with every Critical/Important fixed or ruled in `docs/review-waived.tsv`.
- **Minor findings:** `docs/polish.md`, kept by `tools/polish.py`. Phase 7 closes every open line (`tools/polish.py --open` exits 0).
- **Changing English from here on:** `tools/repl.py F.tsv` (id, old, new), then `tools/consistency.py`. The phase-6 check then fails for
  the chapter you touched, because a story report counts only for the exact text it read: `tools/batches.py chapters`, `tools/review.py story`
  (reads only the changed chapters), `tools/polish.py`, then `tools/translate_check.py`. Collect edits first, so each chapter is read
  once. An answer whose Assessment doesn't open with `ok - all N entries` or `issue - all N entries` is no review: `review.py` exits 1
  and asks again on the next run. Findings to a fix list: `tools/review_fixes.py REPORT --show --out F.tsv`.
- **Earlier:** phases 0–5 passed. See `docs/re/README.md`, `docs/re/debug.md`, `docs/re/script.md`, `docs/re/text-renderer.md`.
- **Next (phase 7):** put the English into the build. Notes gathered while translating:
  - `wrap.encode` drops a leading space: in sentences printed in pieces, the space belongs at the end of the piece before.
  - `wrap.encode(en, box)` makes a slot's bytes; `gfx.edit(name, data)` makes an image's bytes. Neither is called by `tools/build.py` yet.
  - Movie captions need a runtime overlay that also covers the Japanese ones (`docs/re/graphics.md`). Movies without captions: check for speech.
  - Credits images change width and x in their header (centred at 479): check that the engine honours it.
  - EXE strings longer than their slots need relocation; fixed copies at 0xC14 (14 bytes), 0xC24 (24), 0x29C8 (11). The save title line is
    `E.G. (00) %s%s %s %s `; "Present" has 7 letters for a 6-byte field (0x8003A324). Check old Japanese saves still load.
  - Password entry stops at 6 letters (0x800430B0): allow 8 for MOUNTAIN. Unused keyboard cells (rows 3–6) are blank but selectable: disable.
  - Look at in play: board puzzle squares (B468, B469), rank hint C990_0078, sentence pieces printed in a row (HEISI_0004–0007,
    C330_0152–0158, C490_0171–0178, C570_0143–C600_0143, C690_0169/0170), long pages A010_0033–0042, A040_0090/0091, A310_0052, A330_0082,
    split-screen call B050_0046, book title box B010_0021/0022.
- **Open bugs:** none known in the build (it is still Japanese). All graphics and load sizes need checking in later QA.
- **Waiting on the user:** nothing blocking.
