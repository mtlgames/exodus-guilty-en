# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| tools/markers.py | Two original 8×16 bitmaps drawn for the project | MIT | yes | Tilde and literal backslash | Replace slots 0x7E and 0x7F |
| fonts/LiberationSans-Bold.ttf | https://github.com/liberationfonts/liberation-fonts (2.1.5) | OFL 1.1 (`fonts/LICENSE-Liberation.txt`) | yes | Redrawn graphics text (`tools/gfx.py`) | none; drawn into images |
| fonts/LiberationSans-BoldItalic.ttf | same | OFL 1.1 | yes | same | none |
| fonts/LiberationSerif-Bold.ttf | same | OFL 1.1 | yes | same | none |
| fonts/LiberationSans-Regular.ttf | same | OFL 1.1 | yes | Source of `fonts/dialogue.txt`; not in the patch itself | none |
| fonts/dialogue.txt | drawn from the file above by `tools/font.py --bake` (24x13, black and white) | OFL 1.1 | yes | All text the game prints: dialogue, books, choices, menus, items, place names, log | `a`, `f`, `i`, `t` and `*` touched up by hand |

`fonts/dialogue.txt` replaces the game's own 8x15 Latin letters (D19). Edit a letter there by hand, then build.
