# RE notes

Each finding is marked **verified** (how) or **guess** (why). Check of the whole: `python -X utf8 tools/recon_check.py`.

- [container.md](container.md): disc files, the `CD.IMG` index, `!SD!` compression, `TISP`/TIM images, free space
- [script.md](script.md): `SCJM` scripts, string pools, encoding, control codes, text volume, other text in the EXE
- [text-renderer.md](text-renderer.md): BIOS kanji font, glyph lookup, blitter
- [graphics.md](graphics.md): every Japanese element drawn as a picture or burned into a movie

- [debug.md](debug.md): how the scene warp and string viewer hook the game

## Prior work
No fan patch or English release found (one web search, 2026-12-28; **guess** that none exists). Official English
spellings come from the game itself: the character cards and save screen (Ales, Kasumi, Sui) and the EXE's own
English item list (the Option screen's "Item: English / Japanese").

## Tools
`tools/cdimg.py` (list/extract), `tools/sdlz.py` (decompress), `tools/scjm.py` (script parser), `tools/tim.py`
(images to PNG), `tools/gallery.py` (thumbnail sheets), `tools/probes/krom.lua` (font lookups).
