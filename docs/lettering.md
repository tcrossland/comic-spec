# Lettering rules

Summarised from Blambot's guide to comic-book grammar and tradition (https://blambot.com/pages/comic-book-grammar-tradition). Rules marked ✓ are implemented; the rest are on the letterer (you) when writing specs.

## Punctuation
- ✓ Interrupted speech uses a double hyphen `--`, never an em or en dash. Don't swap `--` and `...` for each other.
- ✓ An ellipsis is exactly three periods, with no spaces either side.
- One space after sentence-ending punctuation.
- Sound effects carry no punctuation unless you want a cartoony look.
- In a shouted question, the question mark comes first: `?!` (Spanish: `¡¿…?!`).
- Spell out numbers in dialogue up to twenty; dates, designations and big numbers can be numerals.

## Emphasis and case
- ✓ Dialogue is upper-case.
- ✓ Chat balloons (`kind: chat`) hold screen text, as a message or an AI's answer: sentence case in a sans (Atkinson Hyperlegible Next), in a rounded rectangle, so they read apart from speech.
- ✓ Emphasis is bold italic (`*word*` in specs), not plain bold. Kalam, the default balloon font, has no italic and is already set bold, so there the emphasised words are lettered a size larger instead (1.25 times), as a letterer writes a louder word; Comic Neue, Fraunces and a chat balloon's sans keep their bold italic.
- ✓ Captions for time/place and editorial notes are italic. Spoken captions are roman and in quotation marks (open each caption in a series, close only on the last).
- ✓ Italics for thoughts, transmitted voices, whispers and non-words like *uh*, by choice: `italic: true` on a balloon. A thought balloon is upright unless it sets it, since the cloud already says it's a thought.
- The crossbar I belongs only to the pronoun "I" and acronyms. (Not implemented: needs a lettering font with a contextual alternate.)
- Avoid hyphenating to fit a balloon.
- ✓ Break a line where the reading pauses, not where the width runs out: `\n` in a line's text forces a break (`"...Wow.\n¡La hostia!"`).
- ✓ The balloon fits its lettering: the outline is drawn round the widest line as the font's letters measure it, so a line of `I`s and `L`s isn't given the room of a line of `M`s and `W`s. It is never wider than a count of the line's characters gives, so a line of wide letters keeps the margin it always had.
- ✓ A balloon may set its own lines: `width: auto` gives the fewest lines that leave no word alone on one, shared as evenly as the letters measure, between a floor and a ceiling taken from the panel's width. A last line of one word (a widow) in a balloon of three lines or more at a fixed `width` is a lint warning.

## Balloons
- ✓ Tails aim at the speaker's mouth and stop roughly halfway (50–60%) between balloon and head, and short of the speaker's head as drawn (hair, spikes, ponytail, chin and nose included; a cephalopod's mantle), leaving at least 8 px of paper between the tail's ink and the head's. A tail is never cut below 10 px: a balloon too near the head for that keeps its usual tail, and the lint flags it.
- ✓ Burst balloon for shouting; `small` (small text, roomy balloon) for muttering or sheepishness; `dashed` for whispers.
- ✓ Ovals are the default. `shape: rounded` letters speech in a rounded rectangle, which holds a long line in less room: use it for long lines in a narrow panel or a tight space above the heads, or for a strip whose look calls for boxes throughout (set it on each speaker's cast entry; their bursts, thoughts and chat lines keep their own shapes). Keep one shape for one strip's speech, so a change of shape doesn't read as a change of voice. A rounded box with dialogue in capitals stays speech; `kind: chat` is still the one for screen text.
- ✓ Off-panel speech: tail runs to the border and ends in a squink.
- ✓ Thought balloons (`kind: thought`): a cloud, its tail at least three shrinking circles pointing at the head and stopping short of it, as a tail does.
- Radio/transmitted voices: spiky balloon, lightning tail, italic text.
- Double outline for extra emphasis; wavy balloon and shaky text for distress.
- Call them balloons, not bubbles.

## Placement
- Reading order is left to right, top to bottom: the first speaker's balloon goes top-left.
- Join balloons for one thought; use connectors for separate beats or back-and-forth.
- Never allow tangents: a balloon or SFX almost, but not quite, touching art or a border.
- Don't let balloons cross panel borders unless you do it consistently.

## Lint
`comicspec render` checks each panel's balloons and prints a warning on stderr for each problem it finds, naming the spec, the panel (counted from 1) and the balloon's opening words. The render still succeeds. It flags:

- ✓ A tail that ends on a head: its ink on a person's head as drawn, hair included, or on a cephalopod's mantle and side-on face. A speaker's tail stops short of their own head by itself, so on the speaker's head this means the balloon sits too near it: move the balloon away. On anyone else's head, aim the tail elsewhere. An off-panel tail ends on the border, and an AI has no head.
- ✓ A tail that stops within 8 px of a head without touching it: a tangent. Move the balloon, or aim the tail elsewhere.
- ✓ A tail that crosses another balloon, which draws over it and hides it. A thought balloon's trail of circles counts as its tail, in this check and the one above.
- ✓ A balloon that runs over its panel's border, or whose outline comes within 8 px of the border's inner edge (of the panel's edge, for a borderless panel): a tangent.
- ✓ A balloon that lies over a caption, or whose outline comes within 8 px of one: a tangent. The message counts the panel's captions from 1.
- ✓ A line in a language its speaker doesn't speak, by the speaker's `speaks` in the cast. The language is a guess from common short words in English, Spanish and Catalan, and from the script for Hindi. A line of fewer than three words, or one that mixes languages evenly, gets no guess and no warning. When the guess is wrong, set `lang:` on the balloon. Lines with no speaker, speakers with no `speaks`, and chat lines a person types aren't checked.

It doesn't yet check tangents with the art or SFX.
