# Skill gotchas

- pipeline.md (Identity build): equal-length LZSS matches can use different positions. For Exodus Guilty, the first longest match on the search tree path reproduced every stream, including the original four-byte alignment.

- platform-ps1.md: in the PCSX-Redux QA fork (qa-3, dynarec), writing `pc` from a Lua exec breakpoint is ignored; GPR and RAM writes work, so redirect by changing arguments.
- platform-ps1.md: `takeScreenShot()` 16-bit pixels can have bit 15 set on a black screen, so a raw byte-brightness test calls black "lit"; mask it.
- emulator-qa.md: `scene_states.py --sav-cases` runs the warp script with SCENE_FLAG and no SCENE; a warp.lua that returns early without SCENE never logs SCENE_OK.
- pipeline.md (Extract): an SCJM walker reached EOF while misreading inline choices and answers as opcodes. Checking every branch destination and requiring a reference for every pool index exposed the missing lists and four hidden dialogue calls.
- pipeline.md (Marker): changing equal place names to independent IDs broke a string comparison and selected the first save graphic everywhere. Preserve the comparison aliases and reload the card.
- platform-ps1.md: 544 text tile slots still lost letters after about 270 glyphs. The renderer draws from a shared pool of 280 sprites.
- emulator-qa.md: the opening script printed under a black fade. Probe a loaded field after the first jump. KEYS is reserved by emu.py.
- translation.md (Voiced FMV): faster-whisper with the installed PyAV rejected metadata_errors. Feed decoded mono 16 kHz float samples directly.
- translation.md (Story pass): `qa_gate.py` dates a verdict file by its content, so rewriting the same "ok" for a changed chapter leaves it stale. `tools/story_verdicts.py` puts the chapter's hash in the note. That alone let an unread edit pass (the phase-6 review reversed a line's meaning and the gate stayed green): the report itself must carry the hash of the text its reviewer read, and a verdict counts only while it matches (`tools/review.py`).
- translation.md (Review): a finding parser that only knows one script id per line silently dropped findings about graphics, movies and "id, id" pairs. List every line it can't read as open (`tools/review_fixes.py`, `tools/polish.py`).
- translation.md (Review): one character translated by different agents drifted between eras (Kasumi: 3 dropped g's in 3,766 Present pages, 65 in 416 Future pages). Counting contractions and dropped g's per speaker and era finds it at once; line reviews did not.
- translation.md (Story pass): a verdict script that only looked for findings turned "issue - I could only read 30 of 118 entries" into `ok`, because the report listed none. Read the assessment itself, demand a fixed opening ("ok - all N entries read"), and treat anything else as no review, in the dispatcher and in the gate (`review.fault()` in `tools/review.py`).
- platform-ps1.md: a CLUT word of 0 is see-through. Black lettering redrawn on a paletted image came out as holes until the redraw skipped those entries.
- platform-ps1.md: an English build can move the script size the warp tool checks; identify scripts by their code, not their file size.
- pipeline.md (Insert): relocating only the strings that grew fragmented the EXE text blocks and ran out of room. Lay every string out again, then repoint.
- pipeline.md (Checks): records without a page end share rows with the next one (the cursor carries), so fitting each record alone passed split words. Walk every script branch carrying the cursor until a clear.
- platform-ps1.md: sprites for letters can come from one pool shared with the scene; the backlog page overflows first (most letters on screen). Hook the pool's "empty" path in every tour and fail on it: missing letters at the end of a page are easy to overlook.
- emulator-qa.md (String viewer): checking each page's pixels against the script and font found lost button presses and dropped letters no reviewer saw; it needs no reviewer at all.
- emulator-qa.md (Text coverage): equal strings share one address after relocation; map an address back to every id that has it, or the twins read as never shown.
- emulator-qa.md (Screen tour): a wait op can end early, so take a shot when the wait ends as well as at its planned frame.
- emulator-qa.md: two runs that share a memory card file (one writes, one boots it) must not run in the same pool.
- emulator-qa.md (Visual QA): a translucent caption panel looked clean on the sheet but left the Japanese readable; look once with the contrast raised five times.
- emulator-qa.md: PCSX-Redux with --debugger crawls during memory card checks; give save screens several times the frames.
- emulator-qa.md: other projects can fill the disk for some minutes; a run that failed then says nothing about the build, so re-run it.
