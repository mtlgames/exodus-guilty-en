# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D8 come from the owner's standing answers for harness runs, given before the project started.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-28 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). |
| D2 | 2026-12-28 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-28 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-28 | Abbreviations | engine work first (default), abbreviate | The skill's default, not asked: full names and terms, engine work before shortening. |
| D5 | 2026-12-28 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards). The Japanese logo stays only if it has no official English version. |
| D6 | 2026-12-28 | Specs and plans | need approval, pre-approved | Pre-approved: carry on through every checkpoint. Never create a GitHub release or change the repo's visibility; the run ends at a built and verified release zip. |
| D7 | 2026-12-28 | Existing saves or savestates | - | None provided: build the debug tool. |
| D8 | 2026-12-28 | Review agent | claude, codex, opencode, antigravity | codex, through the skill's `review_agent.py` / `vqa.py`. |
| D9 | 2026-12-28 | Official English names | DVD spellings, Hepburn, corrected | The Hirameki DVDs (2005-06) are the official English release. Their spellings are used as quoted by RPGFan and other reviews (Ales, Masa, Will, Abrahm, Sui, Lalaila, Laily, Lilean, Titi, Tatsuta, Uu, Ii, Gina Ii, Ul/Plen Arc). Exceptions: Richter and Argerich, garbled on the DVD but clearly named after the pianists; "Promised Land" for さだめの地, since the present-era text equates it with Canaan. |
| D10 | 2026-12-28 | Suggestive jokes involving under-age characters | keep, tone down | Toned down: Tatsuta (12), Lily, Sui (17), Kasumi in flashbacks and the child-like Aqua get no sexual or suggestive lines; a harmless joke takes the same place. Plot facts stay. |
| D11 | 2026-12-28 | Item names | disc's own English, new names | The option screen switches between two columns. The "Japanese" column gets this translation's names, the "English" column keeps the disc's own English unchanged. |
| D12 | 2026-12-28 | Long lines | shorten, extra boxes | Nothing is shortened: `tools/wrap.py` breaks lines and splits a long page into extra boxes with the speaker label repeated. |
| D13 | 2026-12-28 | Typed riddles (six keys at most) | shorter answers, engine change | FISH, MOUNT/PEAK, AIR/OXYGEN, LAVA/MAGMA work on the original limit. Phase 7 tries to raise the limit so that MOUNTAIN is accepted. Done in phase 7: eight letters, MOUNTAIN/PEAK. |
| D14 | 2026-12-29 | Captions over burned-in Japanese (default, not asked) | re-encode movies, run-time overlay | Run-time overlay with a dark panel over the Japanese: no footage in the patch, and plain outlined text could not hide the original. |
| D15 | 2026-12-29 | Memory card title (default, not asked) | keep the place name, drop it | Full-width so the BIOS card browser can show it; era, name and play time fit, the place does not. |
| D16 | 2026-12-29 | Message log rows (default, not asked) | drop letters, smaller page | 6 rows a page instead of 8: a page of 7 or 8 full English rows needs more letter sprites than the game has. Nothing is lost, it scrolls one row more. |
| D17 | 2026-12-29 | C330 hand-holding scene with Tatsuta (follows D10) | keep "Smooch.", tone down | "Squeeze." there; the same Japanese sound elsewhere keeps "Smooch.". |
| D18 | 2026-12-29 | First local patch version (unattended default under D6) | 0.9, 1.0 | Use 1.0 for the first verified English patch. Keep the ZIP local. Chapter samples and the limits of testing are documented in both READMEs. |
| D19 | 2026-12-29 | The text font (user, after v1.0) | keep the game's 8x15 Latin letters, a new font | "Dialog text font is ugly, too narrow": every printed text uses a proportional font up to 24 px wide (`tools/font.py`). A container may be widened when a name needs it, place names above all; the item window is 88 px wider for its descriptions. |
| D20 | 2026-12-29 | Publishing (user) | keep local, publish | "Prepare release as v1.0, publish then clean up": the disc with the new font is v1.0 (the earlier local v1.0 ZIP was never published and is replaced), the repository goes public with a GitHub release like its siblings, then the disk is cleaned. Ends D6's ban for this release only. |
