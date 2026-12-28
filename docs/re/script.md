# Scripts and text

## SCJM (`*.SBN` decompressed, 273 files) (verified: all parse to the last byte; `recon_check.py`)
Header, u32 words: 0 `"SCJM"`, 1 file size, 2 `0x20`, 3 code end, 4 text pool start, 5 names pool start,
6 tail start, 7 `0x24` = code start.

Code: instruction = `op u8, types u8`, then up to four operands, two type bits each (low bits first):
1 or 2 = u16, 3 = a nested instruction, 0 = none (types decoder at 0x8001FB08). The interpreters are at
0x80023FFC (160 ops, table 0x800106D4) and 0x80024214 (164 ops, table 0x80010954).

Pools: records `u16 length (incl. NUL); Shift-JIS bytes; NUL`, back to back; a zero length or the next section
ends the pool (4-byte alignment).
- **Text pool** (dialogue, choices, labels): op 0x3B takes a record **index** (20282 records, never out of range).
- **Names pool** (resource names such as `a450`, `bst03`, `m22`, `mov15`): do not translate.

So a translation may change any record's length as long as the record count and order stay, then header words 1,
5 and 6 move. **Guess** (to prove in phase 4/5): the other records (3291 not named by a 0x3B) are reached by other
ops, also by index; no op holds a byte offset into the pool. Code jumps (op 0x01) point inside the code, which does
not move.

## Encoding and control codes (verified: every string decodes as cp932)
Plain Shift-JIS. Backslash codes, counted over unique strings: `\c` page break (18578), `\b<n>` (1111, colour or
emphasis, **guess**), `\i<n>` (344, item name insert, **guess**: seen inside "Ales used \b1\i1\b0"), `\n` newline
(191), `\s` (127), `\w<n>` (45, wait, **guess**), `\h` (38). Speaker names are inline: `【カスミ】`, 91 distinct.
Choices and hidden text also start with `{` in places (**guess**: a flag).

## Volume
23,573 text records, **3,339 unique** (heavy repetition between branch files), about 511,000 characters, about
18,600 page breaks. Chapters by file prefix: `A` (79 files), `B` (67), `C` (114), a few debug/test files.
Translate by unique string and apply to every copy.

## Text outside the scripts (in `SLPS_017.21`, Shift-JIS; dump in phase 4)
About 190 strings: Option-screen help (from 0x81C), item names in Japanese **and official English** (0x13E4-0x1850),
item descriptions, character names (0x21E4), memory-card messages (0x2260-), and a kana table near 0x68400 (the
password puzzle's keyboard). Strings are referenced by address: relocation needs the `lui`/`addiu` pairs.

## The kana password puzzle
`KANABASE.TIO` shows the question 「私とはなに？」 over a kana grid; `KANA.TIO` / `KANAFONT.GTZ` are its cursor
glyphs. An English version needs an A-Z grid **and** new accepted answers in the code or script that compares them
(not located yet; phase 5).
