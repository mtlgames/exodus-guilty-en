# Translator brief - Exodus Guilty (PlayStation, 1998)

You translate part of the Japanese script of Exodus Guilty into English for a fan patch: a talky adventure game in three eras (past: grave;
present: wisecracking treasure hunt; future: road comedy turning tragic).
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the next.
Do all translation yourself; do not dispatch subagents. Don't edit anything except your own `.out.tsv` files.
Read files over ~4 KB in parts (Read with offset/limit); a whole read of a big file may come back cut.

## Read first
1. `docs/style-reference.md` - every voice, approved pairs. Match them.
2. `docs/synopsis.md` down to "# Chapters", then the notes for your scenes in `docs/story/` (table at its end): plot, who is who,
   reveals to protect, jokes with ideas, puzzles. The glossary wins over the notes' term ideas.
3. `build/terms_<batch>.txt` - binding glossary rows for each batch (`glossary.md` has rulings and notes; read its top part and
   "Items" once).

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker (empty)<TAB>box<TAB>limit<TAB>Japanese`. Boxes: dialogue, book, choice (limit = letters on its one line).
The speaker is inside the text: 【カスミ】. `\c` ends a page. Ids run in file order; one entry is usually one whole conversation, but
neighbouring entries can be other visits or branches of the same place.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII: straight quotes, `...`, `--`.
- Keep the page structure: every `\c` of the Japanese, in the same place; page N translates page N. Each 【X】 becomes `[X] ` with the
  English label (`tbl/speakers.tsv`; `check` compares them page by page).
- **No line breaks.** The build wraps at 500 pixels (about 47 letters) x 3 rows and splits a long page into extra boxes by itself, at a sentence end. A page
  reads best at up to ~140 letters. Never drop content to fit. Write `\n` only where the Japanese has a second 【speaker】 on the same page after
  `\n`, or in rank and total-time screens.
- Codes: `\b1`..`\b0` highlight: put them round the same words. `\s` waits for a key at that point. `\w60` pause, `\h`, `\$N` a number, `\iN`
  prints an item name: copy every one. `\iN` prints the bare name ("Titanium Wire"), so write your own "the" and never add a plural s.
  No digit directly after `\b0`/`\b1`: put a space before the code (`the numbers \b11, 2\b0` is fine, the build moves the space; a page starting `\b11` is not).
- An entry that does not end in `\c` goes on in the next entry (or in one of several alternatives), on the same row. Put the space
  between them at the end of the first piece (`[Tatsuta] Hey, ` + `Lalaila!`) and keep the pieces together under 500 pixels (`python -X utf8 tools/font.py "text"`), or end the
  first piece with `\n` to start a new row. Sentences built from alternatives must read right with each one.
- "obtained" lines: `Ales obtained the \b1\i11\b0.\w60\s\h` and `Kasumi lost the \b1\i20\b0.`: no quotation marks round an item name in
  highlight. No "the" before 0 Abrahm's Diary.
- `...` for ‥‥ of any length. A page of only dots is `[Ales] ...`.
- Square brackets only for speaker labels.

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK. If a "glossary" hit is a false
alarm (the Japanese word is not the term), still use the term if it reads well, otherwise leave it and report `FALSE HIT: id`.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt wordplay so the joke
  lands (no translator notes). Fourth-wall jokes stay.
- Keep the speaker audible (voice table). A line any speaker could have said is a mistake. But readable first: a dialect is a few
  well-placed words, not respelled sentences.
- Translate into natural spoken English, not word order. Vary "What?!" / "Huh?" / "Come again?"; interjections (フン, ちぇっ, うぐっ) become English
  ones ("Hmph.", "Tch.", "Urgh...").
- Honorifics stay: Kasumi-kun, Ai-chan, Sui-sama, Reina-san. Western name order. American spelling.
- Lines that match the "Fixed wording" list in the synopsis use it exactly. The same Japanese sentence twice gets the same English.
- Clues, directions, numbers and item hints stay exact.

## Toned lines (ruling, docs/decisions.md D10)
This is an all-ages console release and some characters are under 18: **Tatsuta (12), Lily (child), Sui (17), Kasumi in the flashback with
Argerich (16) and in childhood memories**; Aqua and Leilulu look like children or are animals. For all of these, write **nothing sexual or suggestive**, by them,
about them or towards them, even where the Japanese joke is. Replace the joke in the same spot with a harmless one that keeps the
rhythm and any plot fact, and report `TONED: id`. Tatsuta's crush on Lalaila is a small boy's sweet, clumsy puppy love: chivalry, marriage proposals and food,
never bodies. Examples: C300_0147, Sui's aside about younger boys -> `[Sui] I mean, it's sweet, but you'd have to learn to wash your own socks first.`;
C330_0186, Tatsuta at the bath -> he guards the fire like a knight and brags about it; C210_0214 ちち -> "Pop?" "What, like the drink?" "I mean my father.";
B430_0039 -> leave out his age and the shared bed ("for once you didn't stay up talking with me. Said you wanted to turn in early").
Between adults (Kasumi 18 and Reina, Ales and Flare) keep romance as discreet as the Japanese; crude jokes stay PG-13.

## Consistency
Never edit `glossary.md`. For a recurring name or term not in it, pick a form, use it consistently, and report it.

## Report (reply with only this)
Batches written and entry counts; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `TONED: id`, `FALSE HIT: id`.
