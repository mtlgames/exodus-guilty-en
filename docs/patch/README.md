# Exodus Guilty English patch v{VERSION}

Unofficial fan translation for PlayStation. You need your own dump of the Japanese disc. Please share only the patch. Do not distribute pre-patched discs.

## Check your disc

[Exodus Guilty (Japan), SLPS-01721 on Redump](http://redump.org/discs/quicksearch/slps-01721/), one MODE2/2352 track.

- Original BIN — {BASE}
- Original MD5 — `2af3d5706f9f9deb12397e66148af7a2`
- Patched BIN — {PATCHED}

## Apply the patch

1. Extract the ZIP beside your original BIN and CUE. Keep the originals intact.
2. With [xdelta3](https://github.com/jmacd/xdelta-gpl/releases/tag/v3.1.0) on your path, run this in that folder. Use the BIN as the source.

   ```sh
   xdelta3 -d -B 469983696 -s "Exodus Guilty (Japan).bin" Exodus_Guilty_EN_v{VERSION}.xdelta exodus_en.bin
   ```

3. Save the following three lines as plain text in `exodus_en.cue` beside `exodus_en.bin`.

   ```text
   FILE "exodus_en.bin" BINARY
     TRACK 01 MODE2/2352
       INDEX 01 00:00:00
   ```

4. Cold boot `exodus_en.cue`. Loading an old emulator state can restore Japanese text or outdated pointers. Use Circle to confirm and Cross to cancel. In the field, Start opens System and R1 opens the message log.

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

## Credits and feedback

Original game by Abel, published by Imadio. Independent English patch by the [translation project](https://github.com/mtlgames/exodus-guilty-en) with extensive AI assistance, including Codex. The Hirameki English DVD editions informed the spelling of names. Text and graphics use the Liberation fonts (SIL Open Font License 1.1). This project has no affiliation with the rights holders.

[Report a problem](https://github.com/mtlgames/exodus-guilty-en/issues) with the version, era, location and steps to reproduce it. A screenshot or save helps.
