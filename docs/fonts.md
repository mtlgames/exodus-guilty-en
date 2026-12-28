# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| tools/markers.py | Two original 8×16 bitmaps drawn for the project | MIT | yes | Tilde and literal backslash | Replace slots 0x7E and 0x7F |

Other Latin glyphs use the game's existing font in place. No external font is bundled in the marker build.
