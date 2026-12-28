# Text renderer

The screen is 640x240. Dialogue shows full-width 16x15 glyphs from the **PS1 BIOS kanji font**, about 26-30 per
line in the message box (**verified** by shot, `work/qa/r4`; exact box capacity to be measured in phase 5).

- **Glyph lookup** `0x8004E65C(u16 sjis) -> pointer` into the BIOS font ROM (**verified** by disassembly; the
  emulator probe `tools/probes/krom.lua` sees only the two base-address lookups, 0x8140 and 0x889F, which this
  function makes through `Krom2RawAdd` at 0x8004ED6C). Its only caller is 0x80029258.
- **Blitter** at 0x8002922C (**verified** by disassembly, not traced live): expands each 16-bit glyph row to 4bpp
  with a foreground/background pair into a line buffer at 0x801FC140; a default glyph is at 0x80073298.

## Plan for English (phase 5)
The BIOS has no narrow Latin font, so full-width Latin would give under 30 characters a line. Hook the lookup and
the blitter at 0x80029258: single-byte ASCII draws from our own font (8x15 cell or proportional), about 60 per
line. Find first how the caller walks the string (2 bytes per character assumed) and how it wraps.
