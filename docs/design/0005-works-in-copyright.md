# ADR 0005 — Traces of works in copyright, for the strip that parodies them

**Status:** accepted   **Date:** 2026-12-08

## Context
ADRs 0001 to 0003 vendor an artwork only when it is in the public domain, by age or by its maker's dedication, and
the originality invariant let a work in copyright or a trademark be named and alluded to, never reproduced.

The strip *Caldo* parodies Warhol's *Campbell's Soup Cans* (1962) by hanging beside one of them the packs a
Spanish kitchen has instead: a carton of Aneto's vegetable stock, re-inked eight ways as Warhol re-inked his
subjects, and a pack of Avecrem stock cubes. The joke is that these are the things themselves. A can and a
carton of our own design would be a different, weaker strip, and Warhol's paintings are themselves a pack
design hung on a wall. All three are in copyright, and the packs carry their makers' trademarks.

## Decision
A work in copyright, or a pack that carries a trademark, may be traced and hung in a strip that parodies or
comments on that work. The maintainer decides it, one work at a time. The rest of the originality invariant
stands: no copied character designs, no logo or trade dress used as our own, and nothing lifted for a strip that
isn't about the thing lifted.

Such a work is held to these rules:

- **A trace only.** No scan of it is vendored, and its original isn't downloaded by `scripts/trace_art.py`: its
  entry there has no URL and takes the file with `--source`, as ADR 0003's unpublished source does.
- **Its README entry says what it is.** The entry in `src/comicspec/art/` names the work, its rights holder, where
  the original was found, and under **Licence** that it is in copyright with no licence, traced for parody, and
  for which strip.
- **Shown in its strip only.** It has no artwork page on the site and no panel on the Traced Artworks sheet: the
  strip is the commentary, and the work alone at full size would be a copy.
- **It comes down on request.** If its rights holder asks, the traces and the strip are removed.
- **The repository's MIT licence doesn't reach it.** The licence covers what the maintainer can license. These
  traces stay their holders'; someone reusing the repository takes them on their own judgement.

## Consequences
- A strip can parody a work by showing it, which the earlier rule ruled out.
- The repository now holds files that aren't free to reuse. They are the ones this ADR's README entries mark,
  and nothing else in the art folder changes: every other trace is still public domain. A rendered strip that
  shows one carries its paths, so the strips' CC BY 4.0 licence covers that strip's own drawing and lettering
  and not the work in it; the licence file and the README say so.
- Whether a given use is lawful depends on the country and on the use; this ADR records a decision, not a legal
  opinion. The remedy for a wrong call is removal.
- `painting` hangs these works by name as it does any trace, so a spec outside the repository can hang one
  too. The rules above bind this repository's strips, not the renderer.

## Alternatives considered
- Packs of our own design, evoking the real ones — rejected because the parody is of real things hung as art,
  and stand-ins lose it.
- Keeping the strip and its traces out of the repository — rejected by the maintainer, who wants the strip in
  the gallery.
- A scan in place of a trace — rejected because a trace is already a redrawing in a few flat inks, and a scan
  is the work itself.
- Artwork pages for these works, as every other trace has — rejected because a page shows the work alone, with
  no strip round it.
