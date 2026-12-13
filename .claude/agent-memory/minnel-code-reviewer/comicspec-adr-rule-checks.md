---
name: comicspec-adr-rule-checks
description: Reviewing ADRs and CLAUDE.md invariants (e.g. ADR 0004 real people): summary line vs ADR drift, claims about tests not yet written, plan files addressed to the user
metadata:
  type: feedback
---

Checked 2026-12-07 on the caricature-rule branch (docs only).

- A CLAUDE.md invariant that summarises an ADR drops clauses; check each dropped clause and each word that is
  stronger than the ADR's (ADR 0004: "named by first name" lost "in a strip"; "no private individual" clashed with
  "appears as themselves in a published work").
- An ADR sentence "tests keep X out" when the tests are a later plan stage: verify with grep; the globs
  (`scripts/site_pages.py` collect, `tests/test_site.py`, the examples loop) are non-recursive, so the claim is true by
  construction but no test pins it. Reword to what is true now.
- Plan files in `docs/plans/` are tracked: look for "for you to edit", "your word", "decided in chat" (private
  context addressed to the user) and a drafted Decision that duplicates the ADR and will drift.
- Roadmap outlines: check each trait-gag (eyes, brows) against a "no joke about a body" clause.

Checked 2026-12-09 on ADR 0006 (museum-stated public domain, Yoshida prints).
- A new licence ADR: grep every restatement of the rule (root README licence table, docs/tracing.md "Adding an
  artwork" step 1, docs/spec-format.md `painting` line, spreadsheet-style header comments citing ADR numbers,
  art/README preamble) and check each names the new ADR. Read the preamble aloud: a clause tacked on with "or as the
  museum ... states" can invert the meaning.
- Check a "life+70" test against longer terms (life+80, +100: Mexico, Colombia) and against the US publication term.
- The collections.artsmia.org page is JS-rendered: curl shows no "Rights" text, so the quoted statement can't be
  re-read from the shell.
- Model-drawn copies folders (examples/<strip>/copies.yaml, guarded by tests/test_copies.py; a-dormir added
  2026-12-13): a new folder needs `LICENSE-CC-BY-4.0`'s paragraph naming the folders updated (it named only
  `examples/el-estilo-de/` and "four SVG files") and the roadmap/CLAUDE.md counts. The page-size regex fails closed
  (assert) on a brief without the exact backtick wording; check copies.yaml notes against the SVG panel by panel.
