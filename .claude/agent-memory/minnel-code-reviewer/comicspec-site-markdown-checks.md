---
name: comicspec-site-markdown-checks
description: How text reaches the Zensical site from scripts/site_pages.py (paragraph, alt_text, heading_text) and what Zensical's default extensions still do to it; smartsymbols case and \b re-fire after escapes, probes, test-helper blind spots, the page <title> and search breadcrumb; from reviews on 2026-12-05
metadata:
  type: project
---

Text from specs and cast files reaching the documentation site (first noted 2026-12-05; re-check the code's shape before trusting a detail). Build and workflow checks are in [[comicspec-language-site-checks]].

**Defaults, not plain Markdown.** Zensical's default extensions (`zensical.config.DEFAULT_MARKDOWN_EXTENSIONS`, left in place by `zensical.toml`) format far more than core Markdown: caret, tilde, mark, emoji, keys, smartsymbols, arithmatex (generic), magiclink, attr_list, abbr, def_list, admonition. Probe with a `markdown.Markdown` built from those defaults (configs where truthy), run as `.venv/bin/python -I`. List inline priorities with `m.inlinePatterns._priority`: backtick 190, arithmatex 189.9, keys-custom 185, escape 180 … image_link 150; a pattern above 150 acts inside `![…]`.

**Three writers.** `paragraph` (raw `<p>` with `html.escape`) passes through untouched; descriptions and blurbs use it. `alt_text` backslash-escapes `` \ ` * _ [ ] $ `` for `![…]`. `heading_text` backslash-escapes `` \ ` * _ { } [ ] # + - . ! $ `` (its later shape below).

**ESCAPED_CHARS grow with the extensions.** Under the defaults `m.ESCAPED_CHARS` includes `^ : = ~` and space as well as core's set, so `\=\=x\=\=`, `\:smile\:`, `H\~2\~O`, `x\^2\^`, `\=/\=` render as written, and the search breadcrumb shows them clean too (built and checked 2026-12-05). Entities show raw in the breadcrumb. `/` isn't escapable (`1\/2` shows the backslash).

**Smartsymbols leaks heading_text missed (2026-12-05):** ordinals `1st`, `2nd`, `21st` → `1<sup>st</sup>`; `c/o` → `&#8453;` (℅). Both reach the page, the nav, the `<title>` and search's `title`. Fractions, `(c)`, arrows, `+/-`, `=/=` were covered.

**Since 514177a (2026-12-05)** `heading_text` backslash-escapes `= ~ ^ :` too, and entities only the `(` of `(c)/(r)/(tm)`, `/` between digits, `/` in `c/o` (unanchored), and an ordinal's first suffix letter; it refuses `</title` (re.I). Smartsymbols' patterns are case-sensitive (`(C)`, `C/O`, `1ST` pass through), and so is heading_text's entity pass. Smartsymbols' `\b`-anchored patterns re-fire after an escape: `\_` becomes a placeholder ending in `\x03`, a non-word char, so `_c/o` gives `_&#8453;`; a `\b`-anchored c/o in heading_text would see `_` (a word char) and miss it, which is why it is unanchored. Only `_` is both escaped and a word char. Built probe: h1, page header and nav all keep `&lt;`; only `<title>` (RCDATA) gets the raw text, so refusing `</title` alone is enough there.

**Test-helper blind spot.** `tests/test_site.py::_heading` strips every tag before comparing text, so any extension that wraps text without changing it (`<sup>`, magiclink's `<a>`) passed. Fixed in 514177a: `_heading` now asserts no `<` is left after removing the headerlink and the index's `<a href="x/index.md">`. `test_todays_titles_and_names_need_no_entity_so_the_search_shows_them_cleanly` asserts no `&#` in `heading_text(t)`, names read through `cast_label`, so a future title with `!`, `.`, `-` or `:` still passes.

**Page `<title>` is not escaped by Zensical 0.1.5.** It writes the first heading's unescaped text raw into `<title>` (and a front-matter `title:` raw into both `<title>` and the nav), so a title holding `</title><script>…` runs script. Only tracked specs and cast files feed it. Neither `html.escape` in site_pages nor front matter prevents it; a refusal of `</` in titles and names would.

**Probe recipe.** Single-page probes in-process, then a full build: `git archive <branch> | tar -x` into a scratch folder, `git init -q`, edit a few `title:` lines, run `scripts/site_pages.py` and `zensical build --strict`, then read `site/gallery/<n>/index.html` (`<h1>`, `<title>`) and `site/search.json` (`items[].title`, `items[].path`, the breadcrumb). Remove with `chmod -R u+w` then `rm -r`.

**CI.** Every test that calls `_zensical()` importorskips, so it skips in CI's test job (`uv sync --locked`) and runs only in the site job (`uv sync --locked --group docs`, with an import guard step). Moving an existing test's other assertions behind `_zensical()` drops them from the test job.

**Panel links on gallery strips (first seen 2026-12-08, site_pages `panel_links`/`works_shown`).** Boxes come from `cp<i>` clip paths, which `layout.compose` writes for every panel in order, so index i matches `panels[i]`; svg viewBox equals width/height, so share-of-page offsets are right. The "artwork alone" test excludes `figures`, `balloons`, `inset`, `screen` but not `layers:` (nor page-level `layers`, which draw in every panel) or the background type: a figure in a layer, or a painting hung in a room background, still links. Probe: `dict(panel, layers={'x': {'z': 40, 'items': [{'type': 'figure', 'who': 'tom'}]}})`. Probe all specs with a script that prints `panel_links` per example SVG; today only baja-definicion and traced-artworks link.
