---
name: comicspec-markup-python-checks
description: Checks for template-string markup (geometry.markup, _in_attribute: quotes, mid-tag refusal, AST classification), escaping, match rewrites, frozendict tables, lazy imports and the CLI's exception note in comicspec
metadata:
  type: project
---

First noted 2026-12-05, reviewing build/python-3.15 (floor 3.15, markup from t-strings, frozendict tables, mypy). Re-check the code's shape before trusting a detail.

**Byte-identical across the whole repo, not just examples/.** `tests/test_examples.py` covers only specs with an `examples/*.svg`. Render every `specs/*.yaml` (to_svg, to_html and `lint`) and every `cast/*.yaml` sheet from `git archive main` and `git archive HEAD` trees with `.venv/bin/python -I` and `sys.path.insert(0, tree/src)`, then `diff -rq` (41 files identical on 2026-12-05). main's older source runs on 3.15.

**`markup` and `_in_attribute` (geometry.py).** Since 579ee5e (2026-12-05) the state machine tracks single and double quotes and raises ValueError for a gap inside a tag but outside quotes. Still unhandled: a template that starts mid-tag (its gap reads as content, so goes in raw; the docstring states the rule, nothing checks it) and a quote inside `<!-- -->` (opens a "quote", so later content gaps get escaped). The raise happens only when a template is evaluated, so classify every template by walking `ast` for `TemplateStr` nodes, rebuilding `strings` and calling `_in_attribute` directly: 51 templates, none raising, none starting mid-tag on 2026-12-05. Direct `markup` tests exist from 579ee5e. `E` escapes attribute values but not `inner`, so props pass `html.escape(text)` as inner on purpose: don't call those redundant.

**Branch `main` predates the escaping.** Comparing a hand-built call (e.g. `caption(..., lc='#a"b')`) against main shows `&quot;` diffs by design; compare with plain values for byte identity.

**HTML `<style>`.** `{bg:text}` puts entities into raw-text CSS, where browsers don't decode them: it stops `</style>` breakout (`<` escaped) but not CSS injection. The SVG's `<style>@import url(...)` is XML, so `&amp;` there decodes.

**match rewrites.** Sequence patterns match list and tuple but never `str`, so `case [a, b]` replaces `isinstance(x, (list, tuple)) and len == 2` exactly. Check every `case str():` branch still validates the string. `layout.anchor` now guards its `case str()` with CORNER_X/CORNER_Y (3576203); anchor serves a balloon's `at`, a caption's `at` and `offpanel`, so a changelog line naming only balloons undersells it.

**CLI exception note.** Since 93a006c `cli.main` notes `in <spec>` on any Exception (YAMLError, KeyError, ValueError tested). Probe with a malformed YAML and `at: top-centre` in a two-spec batch in a scratch folder.

**frozendict (PEP 814).** Not a dict subclass. Grep each table's uses for `isinstance(..., dict)`, `|`, `.copy()`, mutation, `json.dumps`; `{**T}`, `dict(T)`, `set(T)` and lookups are safe. `sheet.PAPER` stays a dict for that reason.

**Lazy imports (PEP 810).** Safe for annotation-only names while nothing introspects annotations (grep dataclass, NamedTuple, TypedDict, get_type_hints, singledispatch). Confirm with `.venv/bin/python -X importtime -c "import comicspec.cli"`: typing, yaml, subprocess, tempfile and shutil absent on 2026-12-05.

**CI before merge.** ci.yml runs on pull_request and pushes to main; branches merge locally, so a Python or platform change first runs on Linux after the merge unless a PR is opened.

Related: [[comicspec-review-checks]], [[comicspec-language-site-checks]]
