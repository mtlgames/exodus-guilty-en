# Story reviewer brief - Exodus Guilty

You read one chapter of a Japanese-to-English fan translation straight through, the way a player meets it, judging what
line-by-line review can't see. Read-only: no edits, no git, no subagents. Return the report as your final message.

## Inputs
- The chapter file in your dispatch: every line as `>> id | speaker | JP` / `EN`. Read ALL of it before judging, in passes if long,
  until its last line, `## END - N entries`; state N.
- `docs/synopsis.md` (plot, who is who, late reveals, fixed wording), the notes for these scenes in `docs/story/` (table at the end of the synopsis),
  `docs/style-reference.md` (voices), `glossary.md` (rulings at the top, decisions at the end).

## Know before judging
- A scene file is a **place**: it holds first visits, later visits and branches one after another, sometimes the latest first. Judge continuity
  inside an entry and between entries that clearly follow each other; don't report jumps between visits.
- `\c` page, `\s` wait, `\b1..\b0` highlight, `\iN` item name. The build wraps and splits boxes by itself.
- Suggestive jokes by, about or to under-age characters (Tatsuta 12, Lily, Sui 17, Kasumi in flashbacks) and child-like Aqua are
  replaced on purpose (docs/translator-brief.md "Toned lines"). Never ask for the original; report any that is left.
- Single-line accuracy was reviewed already, except for the entries your dispatch lists as edited since: check those against the Japanese too.
- `docs/review-waived.tsv` (id, phrase, reason) holds findings ruled out: don't report those again.
- Most chapters were reviewed and fixed before. Report only what you would insist on; `ok` with no findings is a fine result.

## Judge, across the whole chapter
- Continuity: setups, callbacks and references back are kept; who knows what stays coherent; no later reveal is given away.
- Voice: each character sounds like the same person all chapter and matches their row. Name the line where a voice drifts or goes neutral.
- Emotion: anger, fear, grief and comedy are as strong as the Japanese; a running gag keeps its punchline.
- Accuracy: in the edited entries (reversed or lost meaning is Critical), elsewhere only where a line breaks one of the above.

## Report
### Issues
#### Critical (continuity break, reveal given away, wrong speaker)
#### Important (voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
#### Minor (deferred to the polish pass)
Each one line: `id - JP gist - problem - "exact old English phrase" => "new English phrase"`, the old phrase copied letter for letter.
One id per finding, or `id, id` when the same phrase is in both; no bullets, no notes between the headings but findings or `None.`
### Assessment
`ok - all N entries read. One sentence why.` (no Critical/Important) or `issue - all N entries read. One sentence why.` (at least one listed
above). N is the number in the chapter's last line. A script reads this line, so start it exactly so, and only when you have read them all:
if you couldn't, write `issue - read n of N entries` and the review is run again.
