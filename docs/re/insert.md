# Insertion (phase 7)

`tools/build.py` calls `tools/insert.py`. `tools/insert_check.py` proves that only the places below changed.
Each item is **verified** in PCSX-Redux unless marked.

## What the check proves
- **Writes** (`tools/audit.py`): every EXE write is logged in `build/writes.txt` with one writer per byte and replayed
  by `tools/romdiff.py --writes`. The assembler's ranges are measured from its output; each hook must replace the
  instructions in `audit.HOOKS`; no branch, jump or address in the original may land in overwritten code.
- **Content:** every script equals the original with the expected English in its pool; every EXE pointer is decoded
  and finds its expected bytes; `jp_left.py` finds nothing (keyboard tile indices, password answers and the
  full-width card title strings are accepted one by one, with a reason).
- **Fit:** `tools/fit.py` draws every script on every branch, carrying the cursor from record to record until a
  `\c`, `\h` or choice list. `tools/english_boxes.py` exports the strings as drawn for the width gate
  (`docs/boxes.tsv`; needs `marker_check.py`'s shots in `work/qa/boxes/`).

## Scripts
Each SCJM pool is rebuilt from `script/` (header words 1, 5 and 6 follow). Place names take the EXE's English so
the save screen's byte comparison still matches. `CD.IMG` members keep their order and grow. The game opens files
by name (`CdSearchFile`), so later files may move.

## EXE strings
All 233 are laid out again inside the text blocks of `tools/exe_text.py`; pointers and `lui`+`addiu` pairs follow.
The memory card title is full-width (the BIOS browser reads Shift-JIS) and leaves the location out:
`ＥＧ（０）　Ｐａｓｔ　Ａｌｅｓ　１２：３４`. The empty slot keeps its row of dashes.

## Code patches (`tools/asm/`)
- "Tiger Gate": the fixed location copy at 0x80022EB0 took 7 bytes, now 12.
- Password entry takes 8 letters (MOUNTAIN). Its buffer and sprite pointers moved into the EXE text blocks. The typed
  letters are 26 pixels wide and apart (32 before), so eight fill the white field; `tools/pictures.py password` types it.
  Unused keyboard cells are blank, so the cursor skips them.
- The text font and everything that measures text: `font.asm`, described in [text-renderer.md](text-renderer.md). It replaces whole
  functions in place; `audit.FUNCTIONS` holds the SHA-1 each must have on the original disc.
- Letters take sprites from one pool (below), and English needs twice the letters of Japanese: `print_letter` only moves
  the cursor for a space (it used to take a sprite), and the message log shows 6 rows instead of 8. The fullest log page
  (`tools/pictures.py log`) has 238 letters of the about 271 sprites a scene leaves; before, its last letters went missing.
- `tools/wrap.py` centres book titles and the rows of stored menus by pixels, whatever the spaces in `script/`.
- Movie captions: see below.

## Movie captions
The player (0x80039950) uploads each 24-bit frame as 16-pixel strips through `LoadImage` at 0x80039744.
`cap_draw` fills a near-black panel over the Japanese (a merely shaded one left it readable) and prints the English into the strip, chosen by movie number and
stream frame (0xCE8(gp)). Caption times in `gfx/movies.tsv` come from the footage frame by frame: the first to the
last frame (15 per second, first frame = 1) where the Japanese is visible, its fades included.
That upload runs in the interrupt that feeds the decoder, and MOV36 has no time to spare: drawing four rows into every
frame dropped a third of its frames and could freeze a broken one for a second. So the caption is drawn once per frame
buffer, and later strips are uploaded in two parts, above and below the panel (`CAPSTATE` marks the strips done).
`tools/probes/movie_frames.lua` logs the frames shown: no movie drops any but MOV36, two at each new caption. The movie number is read from the file name after `sprintf` (0x800399D0).

Code, font and text live in library functions that nothing calls or points at (`movie.CODE`, `movie.DEAD`,
found by scanning every jump, branch and address pair; **static**). Unused room is filled with `break`, so a call
into one would stop the game. All 277 warp scenes load with it.

## Graphics
`gfx.edit` per member; `!SD!` members are compressed again. A colour word of 0 is see-through: redraws with black
ink set `Picture.solid`.

## Old saves
Saves made on the Japanese disc load on the English one (`regen.py --rom build/exodus_en.cue`, edited-save cases).
Their save-list picture falls back to the first place name (**inferred** from 0x80048428).
