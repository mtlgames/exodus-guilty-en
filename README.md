# Exodus Guilty English translation

Unofficial English fan translation of **Exodus Guilty** (エクソダスギルティー; PlayStation, developed by Abel, published by
Imadio, 1998, SLPS-01721): the source text and tools that build the patch.

**[Download the English patch v1.0](../../releases/latest)** for the Japanese PlayStation disc. See the [patching instructions](docs/patch/README.md) in the ZIP for the xdelta3 command and CUE sheet. Cold boot the new CUE instead of resuming an old emulator state.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | English patch |
|---|---|
| Story, dialogue and choices | Translated across all three eras |
| Menus, items and system messages | Translated |
| Password entry | English keyboard and answers up to eight letters |
| Graphics and credits | 96 redrawn images, English credits and romanized names |
| Movies | 24 timed English captions over Japanese text. Original audio unchanged. |

## Known issues and testing

- In **Option → Item**, choose **Japanese** for this translation’s item names or **English** for the original disc’s English names. Both lists are in English.
- The message log scrolls six lines at a time. Memory card titles show the era, character and play time without the location.
- A dark panel covers the original lettering during movie captions. Automated checks found no intelligible speech, but nobody verified the audio by ear.
- Tested in PCSX-Redux (qa-3) with the Japanese BIOS. Chapter samples and a screen-by-screen review covered the extracted text and known scenes. Other branches, real hardware and a continuous start-to-finish playthrough remain unverified. Unused developer notes and placeholder art remain in Japanese.

## Disc checksums

Use a single-track dump of [Exodus Guilty (Japan), SLPS-01721](http://redump.org/discs/quicksearch/slps-01721/). Compare the BIN file.

| BIN | Bytes | CRC32 | MD5 | SHA-1 |
|---|---:|---|---|---|
| Original | 469,983,696 | `69A0DC1F` | `2af3d5706f9f9deb12397e66148af7a2` | `93d4b0eae39a00540c2f70967dbc8271a6961abd` |
| English v1.0 | 470,708,112 | `4999FAF3` | `6e171e237e97871dda8e2b6acfba187b` | `cee140f444534213c8e3822cbe3f88f08cc5ddc5` |

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched disc

Needs Python 3.12+, mkpsxiso and armips (see [tool setup](AGENTS.md)) and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/exodus-guilty-en
cd exodus-guilty-en
git config core.hooksPath tools/hooks
# copy your dump to: rom/Exodus Guilty (Japan).bin and rom/Exodus Guilty (Japan).cue
#   (.bin: 469983696 bytes, SHA-1 93d4b0eae39a00540c2f70967dbc8271a6961abd; the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py                          # -> build/exodus_en.bin + .cue
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` belongs to the game's rights holders and is
included only so the translation can be checked against it. Exodus Guilty is (c) Abel; this project is not affiliated
with them. Do not share patched discs.

The translation was made with extensive AI assistance, including Codex. The Hirameki English DVD editions informed the spelling of names. See [fonts and credits](docs/fonts.md) and the [playtest log](docs/bugs.md). Corrections are very welcome.
