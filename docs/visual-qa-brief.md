# Visual-QA reviewer brief - Exodus Guilty (PS1)

You review contact sheets from the English build's QA tour and give each one a verdict. Read-only: no edits, no git.
`tools/skillrun.py vqa.py` sends you the part from "Judge" on, the glossary and the sheets.

## Judge
Sheet ids: `text/` = dialogue and book pages, three crops a row, in the order the script holds them (one string after the
other, so neighbouring tiles may belong to different conversations or to alternative branches). `pic/`, `save/`,
`menu/`, `movie/`, `scene/` = whole screens. When a second half is given, it is the Japanese original at the same spot.

Read every tile letter by letter. An `issue` is any of:
- Japanese still visible;
- text overflowing a box, clipped by a frame or by another element, touching its neighbour, or running off screen;
- text off-centre where the original centres it;
- garbage tiles, wrong or missing glyphs, stray pixels across letters, leftovers of Japanese lettering or of the previous
  screen;
- a word split mid-line, a blank first row, two words joined without a space, a doubled space, doubled words;
- typos, grammar errors, a sentence that makes no sense, an unbalanced quote or bracket;
- a page or box that should hold text and is empty;
- a name that differs from the glossary.

A defect that repeats is an `issue` on every sheet it shows on. "Looks systematic", "minor" or "nit" is never a reason
for `ok`. Name the tile (row and column, or the text itself) and what is wrong, so it can be found without the sheet.

Standing non-bugs, `ok`:
- on `text/` sheets every page is shot over the same picture (a stone gate with two guards), whoever speaks: the viewer
  does that. Speaker and picture never match;
- `scene/` sheets: each tile is the first moment of a scene the debug warp jumped to. The same stone gate stays behind when
  the scene has not drawn its own picture yet, and a scene that starts without talk shows no text box;
- `scene/` sheets, dark screens with "ADV:NOT FOUND IDO", "FILE NOT FOUND:CHAR00.CHG" or "RET_STACK UNDER FLOW": helper scripts that
  play never starts by themselves. The Japanese disc shows the same messages (compared, all seven);
- a page that ends mid-sentence with "..." or "--" and goes on in the next tile, and pages split at a clause because the
  sentence is longer than three rows;
- the same line shown twice in a row on a `text/` sheet: the page waits for a button and then more text joins it, or two
  versions of a string follow each other;
- a last row of one word: the box is 500 pixels wide and nothing is hyphenated;
- the speaker label in square brackets at the start of each page; "..." as a whole page; thoughts in round brackets;
- dialect: Kasumi, Quake and other rough speakers drop letters ("doin'", "ya", "ain't"); Ii drags vowels;
- capital I and small l look alike (a sans-serif font without smoothing);
- a book page whose first row is indented ("      You have drawn near to the truth."): so in the Japanese;
- white text over a picture seen through the box: the box is translucent in the original too;
- place label and compass box visible over the credits or a title card: the debug warp leaves them there;
- `pic/items1`: the disc's own English item names, kept unchanged ("Trough Found", "Water GRIDER", "Truth of EMBLEM").
  The option "Item: English / Japanese" picks between them and the translated names;
- spoken style, settled in the text phases: comma splices ("Never mind that, we have to go"), "There's" with a plural,
  sentence fragments, French words without accents (Reina; the font is ASCII), commas and periods outside a closing quote,
  "*Sigh*", `!?` for a shouted question;
- as in the Japanese: longer rows of dots ("......", the growing dots in `text/b465`), "SOMEDAY..", "co! op! er! A! tion!", an empty
  page in `text/b_start`, "ancient pact" beside "covenant" (two Japanese words); "let's us" (Titi's speech), "Kyuu..." (`text/c320`), "Sui... san..." (a pause, `text/c750`), Watts's "great big cell phone" (Kasumi
  explains on the next page that it is a radio);
- "water priest" said of Aqua by people who have not met her (she is revealed later); "black door"; "Uu-shama" (Ii's lisp);
  "Laily" said by Tatsuta or Ina (others remark on it); "milkmaid" and "four-eyed frog" (nicknames);
- `text/b050` weights such as "0 kg" or "0.0 kg": a variable, 0 in the viewer; `text/select`: a developer's test menu;
- a page that starts mid-sentence or without a speaker ("'s sure to find a way", "Titi's sure to..."): the viewer starts at a
  piece that follows another one in play; "Demon Blade Exorcism" where the game prints the item's full name;
- checked against the Japanese disc, the same there: the strip of coloured pixels on the top edge of `pic/sumpuzzle`; the LOAD
  or SAVE sign over the dimmed entry above (`save/`); a small menu opened over a bigger one (`submenu`, `gear`); a message box over
  "-NO DATA-";
- `menu/save*`: the box "EG(0) Present Kasumi 99:59" is a test view of the memory card's title, not a game screen;
- `pic/sumpuzzle`: Hebrew letters on the board are the puzzle; `pic/items..a`: "Dummy No. 6" is an unused item of the
  original, and "Book of Exodus" has no description;
- `pic/log`: a stress test; X marks stand for an item name, and the last sentence is cut because the log starts and ends at a row;
- the title logo, Option, Load and Save screens were already in English on the Japanese disc;
- credits: the names are romanised, headings translated; a background picture with nudity-free stills is the game's.
