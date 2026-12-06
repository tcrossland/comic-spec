# ADR 0003 — Artworks dedicated to the public domain

**Status:** accepted   **Date:** 2026-12-06

## Context
ADRs 0001 and 0002 let a strip quote a public-domain artwork as a scan or a trace, and every work so far is in the
public domain by age: Hokusai's print, Leonardo's portrait. A third trace is of a recent work, a pop-art
print after the *Mona Lisa* that the repository's maintainer generated with an AI image tool and dedicates to the
public domain under the Unlicense, which gives up whatever rights exist in it. That is a dedication, not a
licence with terms, but "public-domain" in the
invariant read as "old".

The trace's source is a photograph of the printed copy, framed behind glass. The photograph is kept private.

## Decision
"Public domain" covers a work dedicated to it by whoever made it (CC0, the Unlicense) as well as one there by age. The
README entry in `src/comicspec/art/` says which, and who states it. Nothing else in ADRs 0001 and 0002 changes: a
work under a licence with terms (attribution, share-alike, non-commercial) is still not vendored.

A trace's source need not be published. Its entry then gives the source's SHA-256 and says the file isn't in the
repository; `scripts/trace_art.py` has no URL for it and takes the file with `--source`, refusing one whose hash
differs. A source that is a photograph is pulled square from the picture's four corners, and its haze levelled
out, by settings in the artwork's entry in the script, so the trace is still reproduced from the file alone.

## Consequences
- A recent work can be quoted when its maker has given it up; the README entry carries the claim, and a wrong
  claim is corrected by removing the trace.
- A trace from an unpublished source can be checked only by whoever holds the file.
- What the photograph adds is traced with the picture: here a window's reflection in the glass.

## Alternatives considered
- A category of licensed artworks with their terms recorded — rejected because terms would bind every strip that
  hangs the work and every reuse of the repository under its MIT licence.
- Keeping the trace out of the repository — rejected because the dedication allows it and the `painting` prop
  reads only vendored traces.
- Committing the photograph — rejected because the trace doesn't need it at render time.
