# ADR 0006 — Works their museum states are in the public domain

**Status:** accepted   **Date:** 2026-12-09

## Context
ADRs 0001 to 0003 vendor an artwork only when it is in the public domain, by age or by its maker's dedication.
"By age" has no single date. A work's term ends in one country at its author's death and 50 or 70 years, and in
the United States, for a work first published abroad from 1930 to 1977 whose copyright was restored in 1996, at
95 years from publication.

Yoshida Hiroshi died in 1950. His prints left copyright in Japan with 2000 and in countries of life and 70 years
with 2020. Those he published in 1926 are free in the United States too. Three traced here are later: *The Taj
Mahal in Morning Mist, No. 5* (1932), *Hirosaki Castle* (1935) and *Yōmei Gate* (1937), whose restored United
States terms, if they were restored, run to the end of 2027, 2030 and 2032. The Minneapolis Institute of Art, which
holds the impressions traced, states on each one's page that it is in the public domain. A fourth, *Tōshōgū
Shrine* (1937), is from the Indianapolis Museum of Art at Newfields, whose page states the same.

## Decision
A work counts as in the public domain by age when both hold:

- its term has ended in the country it was first published in and in countries of the author's life and 70
  years; and
- the museum or library that holds the copy traced or scanned states on its own page for that object that the
  work is in the public domain, or releases its image under CC0.

Its README entry in `src/comicspec/art/` quotes the holder's statement with the date it was read, and names any
country where a term may still run and the year it ends. The statement is read on the holder's own page, not on
an aggregator or a mirror.

A few countries keep longer terms than life and 70 years (Mexico's is life and 100). The rule doesn't wait for
them, and an entry needn't list them.

If a rights holder asks, the work comes down, as ADR 0005's do. Nothing else in ADRs 0001 to 0003 changes: a work
under a licence with terms is still not vendored, and a work in copyright in its own country is still ADR 0005's,
for the strip that parodies it.

## Consequences
- A twentieth-century work can be quoted once its author has been dead 70 years and its holder calls it free,
  without waiting for the last national term to end.
- A museum can be wrong, and its statement binds nobody. The README entry carries the claim and the open term;
  the remedy for a wrong call is removal. This ADR records a decision, not a legal opinion.
- Someone reusing the repository in a country a README entry names takes that trace on their own judgement,
  until the year the entry gives. The entries name no open term for any other trace outside ADR 0005.
- Such a work has an artwork page and may hang on the Traced Artworks sheet, as any public-domain trace does.
- A work with no holder's statement, or whose term still runs in its own country, stays out, however old it
  looks.

## Alternatives considered
- Waiting for the United States term to end — rejected by the maintainer: the first of the three would wait
  until 2028 and the last until 2033, for works free in their own country since 2001.
- Taking the country of origin alone, with no holder's statement — rejected because the statement is what a
  reader can check, and it comes from an institution with its own counsel.
- Treating these as ADR 0005's works in copyright — rejected because no strip parodies them, and that ADR keeps
  a work to one strip with no page of its own.
