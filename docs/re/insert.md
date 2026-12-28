# Insertion (phase 7)

`tools/build.py` calls `tools/insert.py`. `tools/insert_check.py` proves that only the places below changed.
Each item is **verified** in PCSX-Redux unless marked.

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
- Password entry takes 8 letters (MOUNTAIN). Its buffer and sprite pointers moved into the EXE text blocks.
  Unused keyboard cells are blank, so the cursor skips them.
- Movie captions: see below.

## Movie captions
The player (0x80039950) uploads each 24-bit frame as 16-pixel strips through `LoadImage` at 0x80039744.
`cap_draw` darkens a panel over the Japanese and prints the English into the strip, chosen by movie number and
stream frame (0xCE8(gp)). The movie number is read from the file name after `sprintf` (0x800399D0).

Code, font and text live in library functions that nothing calls or points at (`movie.CODE`, `movie.DEAD`,
found by scanning every jump, branch and address pair; **static**). Unused room is filled with `break`, so a call
into one would stop the game. All 277 warp scenes load with it.

## Graphics
`gfx.edit` per member; `!SD!` members are compressed again. A colour word of 0 is see-through: redraws with black
ink set `Picture.solid`.

## Old saves
Saves made on the Japanese disc load on the English one (`regen.py --rom build/exodus_en.cue`, edited-save cases).
Their save-list picture falls back to the first place name (**inferred** from 0x80048428).
