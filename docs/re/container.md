# Containers

## Disc (verified: dumpsxiso unpack, sizes)
`SLPS_017.21` (PS-X EXE, load 0x80010000, size 0x82800 after the 0x800 header), `CD.IMG` (194 MB, all game data),
`DUMMY.BIN` (32 MB of padding), `XA/` (`SE0.XA`, `SE1.XA`, `NAME.XA`), `FLY.STR`, `MOV00`-`MOV40/*.STR`.

## CD.IMG index (verified: covers all 94833 sectors with no hole or overlap; `recon_check.py`)
In the EXE at file offset 0x56894: 2087 records of 24 bytes `char name[16]; u32 start_sector; u32 size_bytes`,
ending at 0x62C3C. Sectors are 2048 bytes from the start of `CD.IMG`. The index is ours to rewrite, so files can
grow and move inside `CD.IMG` (**guess** that nothing else hard-codes a sector; test with the identity and marker
builds). The disc has room: `DUMMY.BIN` can shrink.

## Identity build (verified by `python -X utf8 tools/build.py --identity`)
The build verifies the dump with `check_rom.check()`, then runs dumpsxiso and mkpsxiso 2.30 in a fresh
directory under `work/`. The XML uses a relative `tree` path. The reference extraction in `work/disc` is
independent of the build. `cdimg.pack` writes members in index order, pads each to 2048 bytes with
`0x55` and regenerates every record in the EXE. The full raw track matches byte for byte (199,823 sectors).
The cue refers to the renamed BIN. This proves the original layout. Testing changed LBAs still needs a marker build.

## !SD! LZSS (verified by disassembly at 0x8001D040 and a byte-exact round trip of all 310 streams)
`"!SD!"`, u32 output size, then flag bytes (LSB first, 1 = literal). Match = 2 bytes `lo, hi`:
window position `lo | (hi & 3) << 8`, length `(hi >> 2) + 3`. Window 0x400 bytes, zero-filled, write position
starts at 0x3BE. `sdlz.compress` reproduces 273 SBN, 9 GTZ and 28 VMP files. The encoder uses a 66-byte
lookahead, picks the first longest match along a binary tree search path and pads to four bytes with zeros.
The loader (0x8001C704) checks the magic and passes other data through unchanged (**guess** that a raw
script would also load).

## Images (verified: 1150 images render with `tools/tim.py`)
`.BGG .WIZ .EVC .CHG .64K .256 .STF`: 16-byte `TISP` header, then a standard TIM. `.GTZ` (compressed) and `.TIO`
are bare TIMs. `TISP` header words at 8-15 look like placement values (**guess**).

## Free space in the EXE (guess: zero runs only, not trap-tested)
Longest zero runs, RAM addresses: 0x8008F9F1 (4203 bytes), 0x8000F87B (1925), 0x80072D9E (1245),
0x80090DEC (1056), 0x80092456 (938). Before using one, fill it with a trap byte and tour the game, and search for
`lui` pairs that point into it (`references/platform-ps1.md`).

## Load buffers
0x8002895C reads the compressed file into a heap allocation. At 0x800289B4 it loads the !SD!
output size and allocates that many bytes at 0x80016840, decompresses into this second buffer,
then frees the compressed copy. The allocator at 0x80016550 rounds to four bytes and adds a
16-byte header. Both copies must fit simultaneously. No fixed 64 KiB load limit.

The largest original script, B050, occupies 71,709 bytes. Phase 5 grows its 61,176-byte pool
to 128,313 bytes in a 138,846-byte script. The marker gate checks that the pool more than
doubles, then loads the script and draws from it on a cold boot. This establishes a working
size in the tested scene. Heap pressure can change with other resources. Retest the largest
actual English loads and keep the 16-bit per-string length (including NUL).
