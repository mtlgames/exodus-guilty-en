# Translation reviewer brief - Exodus Guilty

You review one file of a Japanese-to-English fan translation (PlayStation, 1998). Read-only: no edits, no git, no subagents.
The check tool already enforced ids, control codes, speaker labels per page, encoding, glossary spellings and box size: judge
translation quality. Return the report as your final message; the controller saves it.

## Inputs
- The pairs file in your dispatch: every translated entry as `>> id | JP` / `EN` with +-2 context lines. Read ALL of it, in passes if
  long, until its last line, `## END - N entries`; state N in your report.
- `docs/style-reference.md` (voices and approved pairs), `docs/synopsis.md` down to "# Chapters" (plot, reveals, fixed wording),
  `glossary.md` (rulings at the top, decisions at the end), and the notes for these scenes in `docs/story/` (table at the
  end of the synopsis).

## Not issues (by design)
- `\c` ends a page, `\s` waits, `\b1..\b0` highlights, `\iN` prints an item name, `\w60` pauses. English has no line breaks: the build wraps
  to 500 pixels (about 47 letters) x 3 rows and splits a long page into extra boxes.
- "Toned lines" (docs/translator-brief.md): suggestive jokes by, about or to under-age characters (Tatsuta 12, Lily, Sui 17, Kasumi in
  flashbacks) and child-like Aqua are replaced with harmless ones on purpose. Do not ask for the original joke. DO report as Important
  any line that is still suggestive about them.
- Honorifics (-san, -kun, -chan, -sama) stay. Jokes may be rebuilt freely. "Residential Area", "covenant", "Promised Land" are rulings.
- An entry may stop mid-sentence when the game prints the next entry right after it.
- Neighbouring entries can be other visits to the same place, not the next lines of the scene.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning, a wrong clue, number or direction.
  Quote the JP and say what it means.
- Consistency: names and terms; the same Japanese line worded two ways; honorifics within a scene.
- Jokes and wordplay that lost their punch; stock phrases that read awkwardly.
- Voice, against the speaker's row: quirks, register and emotional intensity must come through, not neutral prose. Also too much:
  dialect so thick it is hard to read.
- Reveals given away early (list in the synopsis).
- Naturalness: calques, stiff or wordy lines nobody would say.
Only report what you would change yourself, with better English. An empty list is a fine result.

## Report
### Issues
#### Critical (meaning reversed, broken grammar round a code, wrong speaker, reveal given away)
#### Important (clear mistranslation, inconsistency, voice flattened, joke dead, still suggestive about a minor)
#### Minor (style; deferred)
Each one line: `id - JP gist - problem - "exact old English phrase" => "new English phrase"`. The old phrase must be copied letter for letter
from the EN line (without the speaker label unless it changes) so that it can be replaced by a script.
### Assessment
Approved | Needs fixes - one sentence why.
