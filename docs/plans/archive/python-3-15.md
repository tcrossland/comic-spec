# Plan: Python 3.15, and the code modernised   (approved 2026-12-05)

**Status:** done (2026-12-05)

Work goes on one branch, `build/python-3.15`, reviewed once by `minnel:code-reviewer` before it merges; each commit records the Definition of Done's commands in its body. In planning, the user chose the wholesale scope: beyond 3.15's own features, match statements, default encodings, template strings for markup and type hints throughout. The rendered output must not change: after every stage the examples re-render byte-identical, except where stage 4 deliberately escapes text, which no example contains.

## Goal
Require Python 3.15 (released 2026-10-09), test on it alone, and bring the code up to what Python 3.11 to 3.15 offer.

## Out of scope
- Converting path data (`d=f"M{f(x)} …"`) to template strings: it interpolates numbers only, so a template adds nothing there.
- Type hints in the tests.
- Rewriting code into dataclasses or other structures: the modernisation keeps each function's shape.
- Cutting a release (the user cuts releases).

---

## Stage 1 — The floor, CI and docs   [done]
- [x] `requires-python = ">=3.15"`; drop the "Zensical needs Python 3.11" clause — files: `pyproject.toml`
- [x] CI's test job on 3.15 alone, the site job and Pages on 3.15 — files: `.github/workflows/ci.yml`, `.github/workflows/pages.yml`
- [x] "Python 3.15 or later" and `python3.15 -m venv .venv` in the install steps; the Site command drops "(needs Python 3.11+)" — files: `README.md`, `CLAUDE.md`
- [x] CHANGELOG Unreleased, Changed: the new floor

## Stage 2 — 3.15's features   [done]
- [x] Lazy imports (PEP 810): `lazy import yaml` at the top of `spec.py`; `shutil`, `subprocess`, `tempfile` lazy in `png.py`; importing the CLI went from about 27 ms to 18.7 ms (median of six), all from `png.py`'s three, since `yaml` was already imported inside `_read`
- [x] `re.prefixmatch` for the soft-deprecated `match` — files: `language.py`, `tests/test_comicspec.py`
- [x] Unpacking in comprehensions (PEP 798) for the two loops that flatten — files: `language.py`, `scripts/site_pages.py`
- [x] `frozendict` (PEP 814) and `frozenset` for the module-level lookup tables and defaults, not `sheet.PAPER` (panel data, where `isinstance(..., dict)` applies); a test that each refuses assignment

## Stage 3 — Match statements and encodings   [done]
- [x] If/elif chains that test one value against literals become `match`; chains testing different conditions stay
- [x] Spec values accepted in more than one shape are parsed with structural patterns (`case [str(name), int(hand)]`), one `case _:` for the error: `hold`, a cephalopod's arms, `eyes`, a balloon's `at`, a background, `speaks` (the user asked for pattern matching during stage 2)
- [x] A spec that fails to load or render gets an exception note (`add_note`, 3.11) naming its file, so a batch render says which spec broke
- [x] Drop the explicit `encoding="utf-8"` arguments: 3.15 reads and writes UTF-8 by default (PEP 686)

## Stage 4 — Markup with template strings   [done]
- [x] One renderer in `geometry.py` turns a `string.templatelib.Template` into markup, escaping each interpolation; `E` and the raw markup fragments use it, and the `html.escape` calls it makes redundant go
- [x] Test first: a colour holding `"` and a line holding `<b>&` come out escaped and the SVG parses
- [x] CHANGELOG Unreleased, Fixed: spec values with quotes or angle brackets are escaped

## Stage 5 — Type hints   [done]
- [x] Every function in `src/comicspec` and `scripts/` annotated, with `type` aliases for the recurring shapes (`Point`, `Markup`, `Params` in `geometry.py`; a few local to one module), and no `# type: ignore`
- [x] mypy in the `dev` extra and CI, after reading its licence from its own metadata and checking it parses 3.15's syntax; if it can't, the hints land without the CI step and the deviation is recorded

## Stage 6 — Close   [done]
- [x] `minnel:code-reviewer` on `main..build/python-3.15`; merge, push and CI on 3.15 on the user's say-so; archive this plan and clear Now

## Verification (each stage)
- `.venv/bin/pytest -q`; `.venv/bin/comicspec render specs/*.yaml -o out/`; examples re-rendered with CLAUDE.md's command and `git status examples/` clean; the strict site build where `scripts/` changes.

## Deviations
- Stage 3: a cephalopod's arms keep their `isinstance` check: "a number but not a bool" needs a guard that repeats the old test, so a pattern adds nothing. `spec._background` keeps its `if`: any empty value means no background, which a pattern would have to spell out case by case.
- Stage 3: `layout.anchor` now refuses an `at` that is neither a corner nor a point with a named `ValueError`; it used to fail with an `IndexError` or `KeyError`.
- Stage 4: `E` escapes its attribute values with `html.escape` rather than through a template: its attributes are built one by one, outside any tag, so the renderer has no tag to see them in. `fonts_css` now returns the plain URL, which the SVG's `<style>` escapes as text and the HTML's `href` as an attribute; it used to return it escaped. The output stayed byte-identical: the HTML pages already escaped the URL's `&`.
- Stage 5: mypy 2.4.1 (MIT, read from its METADATA) parses 3.15's syntax, so the CI step landed. `types-PyYAML` (Apache-2.0) gives it yaml's stubs. Its own dependencies are MIT, Apache-2.0, PSF-2.0 and MPL-2.0 (`pathspec`), all in the `dev` extra only.
- Stage 5: the `typing` and `collections.abc` imports are `lazy from`, since nothing uses them at run time; `typing` no longer loads with the CLI. The annotations still cost about 4 ms at import, spread across the modules (larger bytecode): a median of 46.2 ms against Stage 4's 42.4 ms, measured side by side today. Stage 2's 18.7 ms doesn't reproduce: the same commit measures 43 ms now, so its figures hold only against each other.
- Stage 5: removing lettering's two `# type: ignore`s took small rewrites: `clear` became a nested function after the early return, and the balloon's target is bound with a walrus.
- Stage 6: the review found three Warnings, fixed on the branch. The CLI's note naming the file now goes on any error, not only a `ValueError`. `anchor` refuses a malformed corner name (`top`, `top-centre`) as well as a malformed point. `markup` escapes single-quoted attributes too and refuses a value inside a tag but outside quotes, which made the caption's optional italic two templates. Its suggestions followed: a test checks every template's form ahead of time, and the frozen-tables test covers the corner tables. A second review of the fixes found nothing Critical or Warning.

## Decisions
- Wholesale scope (the user, in planning).
