# Skill gotchas

- pipeline.md (Identity build): equal-length LZSS matches can use different positions. For Exodus Guilty, the first longest match on the search tree path reproduced every stream, including the original four-byte alignment.

- platform-ps1.md: in the PCSX-Redux QA fork (qa-3, dynarec), writing `pc` from a Lua exec breakpoint is ignored; GPR and RAM writes work, so redirect by changing arguments.
- platform-ps1.md: `takeScreenShot()` 16-bit pixels can have bit 15 set on a black screen, so a raw byte-brightness test calls black "lit"; mask it.
- emulator-qa.md: `scene_states.py --sav-cases` runs the warp script with SCENE_FLAG and no SCENE; a warp.lua that returns early without SCENE never logs SCENE_OK.
- pipeline.md (Extract): an SCJM walker reached EOF while misreading inline choices and answers as opcodes. Checking every branch destination and requiring a reference for every pool index exposed the missing lists and four hidden dialogue calls.
