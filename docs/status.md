# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon, not started. No build yet.
- **Done:** Phase 0 (2026-12-28): template wired, emulator and disc tools fetched, original disc boots to the title
  menu (`tools/routes/boot.txt`), scripted pad input and Lua work (`emu.py --selfcheck`), guard hook blocks its canary.
  Keyboard input in the emulator's window was not tried (unattended run).
- **Next:** Phase 1. What setup already showed:
  - The disc is one data track, 42 files (`work/disc/tree/`, already unpacked here). `CD.IMG` (194 MB) is by far the
    biggest non-movie file, so scripts, art and voices are probably packed in it (guess, not opened yet).
    `SLPS_017.21` is 536,576 bytes. About 35 `.STR` movies under `MOV00`-`MOV40`, plus `XA/NAME.XA`.
  - The title menu (up from about frame 1700) is 640x240 with Load / New Game / Option already in English; the
    logo has a small Japanese subtitle (エクソダスギルティー) under the English name. The Abel logo card says 制作・著作.
  - Not looked into yet: earlier fan patches, official English names.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
