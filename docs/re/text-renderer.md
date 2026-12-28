# Text renderer

The screen is 640x240. Dialogue fits 25 full-width 16x15 BIOS kanji or 50 single-byte Latin glyphs per line.
The marker tour verifies the latter in PCSX-Redux. See [the measurements](../boxes.tsv).

- **Glyph lookup** `0x8004E65C(u16 sjis) -> pointer` into the BIOS font ROM (**verified** by disassembly; the
  emulator probe `tools/probes/krom.lua` sees only the two base-address lookups, 0x8140 and 0x889F, which this
  function makes through `Krom2RawAdd` at 0x8004ED6C). Its only caller is 0x80029258.
- **Blitter** at 0x8002922C (**verified** by disassembly, not traced live): expands each 16-bit glyph row to 4bpp
  with a foreground/background pair into a line buffer at 0x801FC140; a default glyph is at 0x80073298.

## English renderer (phase 5)

Use the game's native half-width path. The parser at 0x8002A4E4 calls 0x80029FBC once per byte.
Bytes under 0x80 go through 0x80029928 and 0x80029400. The Latin bitmaps start at EXE offset
0x63AB8, 16 bytes per character from space, MSB left. The printer draws 8x15 with a 10 px advance.
0x80029AFC advances by half the full pitch and wraps immediately on reaching the width.
Do not add a newline after an exactly full row. The wrap ignores word boundaries.

Backslash is a command introducer. For a literal backslash use byte 0x7F. The marker build draws
new glyphs for that and 0x7E (originally an overbar). Keep those edits in the English build.
The torture page has a 50-character ID line, all printable ASCII, two spaces and MWX, then a
second page with a short odd-length line. The probe captures the bytes entering the ASCII blitter.
See work/qa/boxes/talk/f004460.png and final.png. No code patch or new font is needed.

The font records start at 0x80072D78 with stride 40. Offsets 8/10 are pitch, 16/18 cursor,
24/26 origin, 28/30 dimensions. The usual box is 500x52 at (66,162). The real last row
is y198. A fourth row draws below the frame. Names are inline. The R1 backlog uses its own
540 px area, verified with an item insertion. Keep the original window's smaller line limit.

The book panel is 500x192. Ten rows fit, but 500 characters stop around the middle of row six.
0x80017E04 allocates from 280 sprite records shared with the scene. The 544 half-cell slots
at 0x801FC340 and 512 text records at 0x801EB140 are not the limiting pools. Use at most
240 rendered characters per book page and 50 per line. The measured page fills rows one and ten
and exercises all intervening rows. Split longer pages using \c. Check backlog scrolling in QA.

When the pool is empty 0x80017E4C runs and the letter is silently dropped. The tours hook it, so any missing letter fails
them. The message log's page is drawn by 0x8002B464-0x8002BAE4, row printer 0x8002B278, font 4.

## Control handling

The dispatch table starts at 0x8001113C. \n advances one row, \c waits and clears, \h clears,
\s waits without clearing. \w takes a decimal delay, \b changes style, \i reads an item ID and
\$ prints a variable as full-width digits. Numeric commands use the scanner at 0x8002A464.
Keep digits away from the end of a numeric argument. Preserve script effects separately from
line wrapping. The item setting at 0x80092320 selects between both pointers at 0x80072C38 + 8*ID.
Test both columns. The shipped English names are already ASCII.
