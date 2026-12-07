# ADR 0004 — Caricatures of real people

**Status:** accepted   **Date:** 2026-12-07

## Context
Every cast member so far is invented. The Originality invariant says what a strip may do with someone else's
work or trademark, and nothing about a living person. A strip outlined in `docs/roadmap.md`, a parody of a 2026
documentary, draws the three people at the film's centre, and more parodies of films and news will follow it.

A drawing of a real person can do harm that a quoted painting can't: it can put words in their mouth, pass an
invention off as fact, or mock what they are and not what they did. The figure is also posable, so a cast file
for a real person can be put in any scene by any spec. The limits have to be written before the first such file
exists.

## Decision
A strip may caricature a real person within these limits.

- **Who.** A public figure, or someone who appears as themselves in a published work the strip parodies, and
  then only as that work shows them. Nobody else: a private individual, here anyone who is neither, is never
  drawn. No child, whoever they are.
- **What for.** Satire, parody or commentary on what the person has done or said in public. Not endorsement or
  advertising, and never a joke about a protected trait or a person's body.
- **What the gags rest on.** The public record (a court's findings, the person's own published statements) or
  the parodied work. No invented private fact, nothing sexual, and no invented line presented as a real quote:
  the lines are ours, and the strip is plainly a comic.
- **How they are drawn.** As our own posable figure, from traits put in words: hair, eyes, a beard, a prop. No
  photograph or film frame is traced or copied, and a reference image is never committed. A look taken from
  a character in `private/` never goes into one of these files.
- **How they are named.** By first name in a strip. A full name appears only where a document has to say whom a
  figure is based on: the cast file's comment, the strip's outline, its alt text.
- **Where they live.** `cast/public/<first-name>.yaml`, pulled into a spec with `from: public/<first-name>`. They
  get no character sheet and no page under Cast on the site, so a caricature is only ever published inside a
  strip that gives it its context.
- **Saying so.** The strip's alt text and its spec's comments say that it is a parody, and of what. Each fact a
  gag rests on has its source in a comment in the spec.

A strip that draws a real person is checked against this list line by line before it merges.

## Consequences
- Parodies of films, trials and news can draw the people in them, and a reader can tell who is meant.
- Each such strip costs more: every detail a gag uses is checked against a source and cited, and one that can't
  be confirmed is cut.
- `cast/` now holds two kinds of file. The site's cast pages and the sheets in `examples/cast/` read only the
  top folder: their globs do not recurse.
- The rule sets no procedure for a person who objects to a strip. A request would be decided when it arrives,
  and a strip found to break this list is corrected or removed as any other defect is.
- A private individual, as "Who" defines one, can't be drawn at all, whatever the joke.

## Alternatives considered
- No real people — rejected because parody of public conduct is what much of the form is for, and the limits
  above keep it to that.
- Unnamed look-alikes — rejected because a caricature that hides its target says less clearly that it is
  satire, and a wrong guess at who is meant lands on someone else.
- A take-down clause promising removal on request — rejected because it would let the subject of a satire
  withdraw it; the limits above are the test a strip is held to.
- Character sheets for public figures, as invented cast have — rejected because a sheet shows the figure with
  no parody round it.
