# Scripts and text

## Reproduce the extraction

Run `python -X utf8 tools/extract.py --check`. This verifies the original dump, unpacks it into a fresh
temporary directory and compares the sources in `script/` with the extraction. It checks all decoded
strings through the table encoder and compares complete text pools, symbol tables and padded EXE blocks
byte for byte. Use `--out work/redump` without `--check` for a separate dump. It refuses to overwrite JSON.

The check covers the SCJM pools and the known executable blocks below. It cannot prove what is drawn,
whether a relocated reference still works, or whether a picture, movie or code-built string needs translation.
See [graphics.md](graphics.md) for the separate graphics and movies survey.

## SCJM

Verified on all 273 decompressed SBN files by `tools/scjm.py` and the extraction check.
The eight little-endian header words are magic `SCJM`, size, code start (0x20), code end,
text start, resource names start, tail start and a field that is 0x24 in 253 files and zero in 20.
The files with 0x24 begin with a jump at 0x20.

Instructions start with an opcode byte and a types byte. Read four 2-bit types, low bits first.
Types 1 and 2 consume one u16 each. Types 0 and 3 consume no bytes. Type 3 appears to take a computed
value (inference). Treating it as a nested instruction hid four messages after opcode 0x6B.
The types decoder is at 0x8001FB08. Interpreters are at 0x80023FFC (160 ops, table 0x800106D4)
and 0x80024214 (164 ops, table 0x80010954). The immediate branches 0x01 and 0x05 target
`0x20 + 2 * operand`. Every such target lands on an instruction boundary.

Two commands carry lists after the types byte (zero in both). For 0x67, read a u16 count N, then N
records of four u16 words each. The first word is a text index. The other three appear to control
availability. Read one more counted list per main option. In B050, two menus have 14 subchoices under
the first option and one also has two under the third. For 0x86, read a u16 count and that many u16
text indices. All five text commands reference records by index, including those in the inline lists.

| Command | Use | Pool records | Unique |
|---|---|---:|---:|
| 0x3B | Dialogue | 20,286 | 3,115 |
| 0x67 | Choices | 139 | 138 |
| 0x6E | Location | 258 | 57 |
| 0x6F | Book pages and narrative panels | 1,660 | 19 |
| 0x86 | Password answers | 1,230 | 10 |
| Total | 30,036 references | 23,573 | 3,339 |

Between code end and text start are 70 symbols across the corpus, each a u16 target in the same
word units as branches, then a u16 length including NUL and the label. Four zero bytes end this table.
These look like developer labels and are preserved as data. Every target is an instruction boundary.

Both pools consist of a u16 length including NUL, bytes and NUL, repeated until a single zero u16.
There is no alignment. Resource names are ASCII identifiers. The tail is two zero bytes or
`01 00 00 00 00`. All text pools together occupy 4,988,745 bytes. For insertion, preserve the
order and indices, then adjust header words 1, 5 and 6 for the new size. Test growth in the marker
build before assuming the runtime buffers can hold it.

## Source format

Each scene has a JSON array in viewer index order. `A010_0000` is A010 record zero. `offset` is the
decompressed byte offset of the length word. `ptr` lists the byte offsets of every index operand.
The first occurrence of each byte string within its box type owns the Japanese and translation fields.
The other 20,234 slots refer directly to that ID through `ref`. Allow a nonempty per-slot translation
to override the reference on insertion. `--lang` selects the target field (default `en`).
Leave `max` unset until phase 5 measures the boxes. `script/data.json` contains the symbols and two
fixed maps. Exclude rows marked `data` from normal translation and markers.

The source table is built in memory from canonical CP932 codes by `extract.japanese_table` using
`tools/tbl.py`. All 510,868 characters of unique scenario text decode without hex escapes.
Preserve whitespace, punctuation, inline speaker names like 【カスミ】 and backslash commands.
Counts in unique scenario text are 18,578 page breaks `\c`, 1,111 `\b`, 344 `\i`, 191 `\n`, 127
`\s`, 45 `\w`, 39 `\$` and 38 `\h`. Some take decimal arguments. Inferred uses include
emphasis (b), item insertion (i), wait (w) and numeric substitution ($). Verify during phase 5.
The EXE also uses literal byte 0A to separate menu entries, represented by `{lf}`.

## SLPS_017.21

`tools/exe_text.py` lists the exact half-open blocks. The 233 C strings occupy 6,260 bytes including
NUL and padding to a four-byte boundary. They include options, save names and formats, card messages,
menus, descriptions, era and location names. A scan also found short strings in the high data area
(0x81F3C, 0x82074, 0x82A60, 0x82C20). All 233 have references. `script/EXE.json` uses hex file offsets
in IDs and in `ptr`, with a single offset for a pointer word and `high+low` for a LUI/ADDIU pair.
There are 241 sites. The latter are static candidates, so verify them before patching. Three copies
of the prologue label at 0x29C8 share a LUI and copy exactly 11 bytes including the terminator.

The pointer pairs at 0x63570 descending by eight give all 40 Japanese and official English item names.
Four strings live at 0x82074–0x82093, including Torch. Follow `pair` to find the corresponding ID.
The English originals have status `data` for glossary use. The little-endian punctuation map at
0x7AA80 is font data. A separate survey of all other CD.IMG members after decompression found no
matches for the 88 inline speaker labels of two or more characters. Kana-like runs occurred in
image and map data. The scan found no further prose blocks.

## Password puzzle

KANABASE.TIO shows 「私とはなに？」. KANA.TIO and KANAFONT.GTZ supply cursor glyphs.
The 102 two-byte cells at EXE offset 0x68400 include kana, blanks (`xx`) and action cells (`de`, `fx`).
The address pair is at 0x32BE0 and 0x32BE4. B010 has an example 0x86 list at 0x38C with indices
23 and 24 (ようがん and まぐま). Coordinate the ten answer keys with the four riddles and the
Latin keyboard. Test acceptance and rejection in the emulator before relying on the inferred comparison.
