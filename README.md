# Exodus Guilty English translation

Unofficial English fan translation of **Exodus Guilty** (エクソダスギルティー; PlayStation, developed by Abel, published by
Imadio, 1998, SLPS-01721): the source text and tools that build the patch.

**Work in progress:** there is no playable patch yet. Progress is in [docs/status.md](docs/status.md).

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue and story | Not started |
| Menus and system messages | Not started |
| Graphics with text | Not started |
| Voiced movies | Not started |
| Credits | Not started |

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

Needs Python 3.12+ and your own dump of the Japanese game.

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

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
