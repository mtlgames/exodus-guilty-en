# Exodus Guilty (PS1) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json); `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work; never paste a `plugins/cache/<hash>` path. One-time after cloning: `git config core.hooksPath tools/hooks`.

## Commands (run from repo root)
`tools/skillrun.py NAME.py ...` runs any skill script from any shell.
- Setup:    `python -X utf8 tools/doctor_check.py` (phase-0 check: doctor, guard, smoke of the original disc)
- Build:    `python -X utf8 tools/build.py` -> build/exodus_en.bin + .cue (English; `tools/insert.py`, `tools/movie.py`, `tools/asm/`). `--identity` checks the unedited rebuild against the dump.
- Insert:   `python -X utf8 tools/insert_check.py` (phase 7: build, compare with the original, check, polish, graphics, smoke)
- QA:       `python -X utf8 tools/qa_tour.py [STEP ..]` shows every string, menu, picture, movie caption and scene of the built disc (~25 min, unchanged scripts skipped; its header has the steps and the review commands); `python -X utf8 tools/qa_check.py` is the phase-8 check. After a text edit: build, `qa_tour.py`, review the changed sheets, `qa_check.py`.
- Markers:  `python -X utf8 tools/marker_check.py` builds with `--markers`, boots and measures all groups (`docs/boxes.tsv`, `work/qa/boxes/`).
- Extract:  `python -X utf8 tools/extract.py --check` verifies script/ against the original disc. Use `--out work/redump` without `--check` for a fresh copy.
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this)
- Smoke:    `python -X utf8 tools/skillrun.py emu.py build/exodus_en.cue --out work/qa/smoke --route tools/routes/boot.txt --smoke` (ends on the title menu; original disc: `"rom/Exodus Guilty (Japan).cue"`)
- Warp:     `python -X utf8 tools/skillrun.py emu.py build/exodus_en.cue --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='<name>'" --debugger --frames 12000` (+ `--var STRING=<n>`: string viewer; never ask the user to play to a scene)
- Scenes:   `python -X utf8 tools/debug/regen.py [--resume]` (all 277 states + proof shots, `work/states/scenes/`); English disc: add `--rom build/exodus_en.cue --var ANY_SIZE=true --out work/qa/regen-en`
- Release:  `python -X utf8 tools/release.py --version X.Y` (add `--force` to rebuild the same version locally, never publish without the user)
- Unpack:   from `work/disc/`: `../../tools/mkpsxiso/*/dumpsxiso.exe -x tree -s layout.xml "../../rom/Exodus Guilty (Japan).cue"` (relative `-x`, or the rebuild packs the wrong tree)

## Paths
- Original disc: `rom/Exodus Guilty (Japan).bin` + `.cue` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). One MODE2/2352 track, boot file `SLPS_017.21`.
- Emulator: this repo's own PCSX-Redux in `tools/pcsx/` (release `qa-3`, https://github.com/mtlgames/pcsx-redux/releases/download/qa-3/pcsx-redux-qa-f22bab49-win64.zip; gitignored), BIOS `tools/bios/scph5500.bin`. Also `tools/mkpsxiso/` (v2.30), `tools/xdelta3/` (v3.1.0), `tools/armips/` (v0.11.0). Refetch with `tools/skillrun.py fetch_emu.py pcsx|psx-bios|mkpsxiso|xdelta3|armips`; versions in `tools/*/SOURCE.txt`.
- Unpacked disc: `work/disc/tree/`, `work/disc/layout.xml`. Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/`. Tables: `tbl/`. Glossary: `glossary.md`. Text font: `fonts/dialogue.txt` (`tools/font.py`, `tools/asm/font.asm`). RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
