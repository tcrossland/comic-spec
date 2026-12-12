# Three ways to have a model draw a strip

A language model can produce a comic strip by writing a comicspec spec, by typing SVG directly, or by writing a program that emits SVG. This page records what each route cost in time and tokens for one strip, on two models, measured on 2026-12-12.

In short: the spec route produces the fewest output tokens but takes the most turns, so no route is clearly cheaper; the spec was the quickest to write on both models; and rendering time doesn't matter on any of them.

## What was measured

Each run was one agent, started fresh with the same brief and no sight of any earlier answer, working on one of three routes:

| Route | What the model writes | What draws it |
|---|---|---|
| Spec | a comicspec YAML spec | `comicspec render` |
| Typed SVG | the SVG markup itself, with no generator or template | nothing: the file is the drawing |
| Script | a Python program, standard library only | the program, which emits the SVG |

Every agent rendered its strip to a PNG, looked at it, and was allowed at most three rounds of looking and fixing. The spec agent could read this project's documentation and other strips' specs, and use only what the renderer already has. The other two were given the brief and nothing else.

The models were Claude Fable 5.2 (`claude-fable-5-2`) and Claude Sonnet 5.5 (`claude-sonnet-5-5`), both run as subagents in Claude Code. The renderer was comicspec at commit `6a86772` (after 0.19.0).

Agent time and tool calls are what Claude Code reports for each agent. Token counts are summed from the usage recorded for each of the model's replies in the agent's transcript. Render times are the mean of five runs on one macOS machine.

## The brief

The strip is [*Three Eyes*](gallery/three-eyes/index.md), a six-panel strip in the gallery. Each agent got this and no more:

> A six-panel comic strip in English, set in a living room on a snowy night at Christmas (a dressed tree, a lamp, a ginger cat). Two characters: Kai, a small boy with spiky brown hair, a green top and brown trousers; and Tom, his dad, with blond hair in a quiff, a slate-blue top and dark trousers, seated with a mug. Page about 1200 px wide. Lettering in capitals in speech balloons with tails pointing at the speaker.

| # | Shot | What we see | Lines |
|---|---|---|---|
| 1 | wide | Tom sits with his mug. Kai stands holding up a sheet of paper with a row of three eyes and three single eyes drawn on it. | Kai: A GLEEOK HAS THREE EYES. KEESE AND HINOXES AND FROXES HAVE ONE EYE. |
| 2 | close-up | Kai, eager, eyes wide. | Kai: GUESS WHICH MONSTER HAS THE MOST EYES? DO YOU KNOW WHICH ONE, DADDY? |
| 3 | close-up | Tom, smug, mug in hand. | Tom: GANONDORF. |
| 4 | close-up | Kai, asking. Tom answers from off-panel. | Kai: WHICH STAGE? / Tom (off-panel): STAGE THREE. |
| 5 | two-shot | Kai grinning, arms crossed. Tom deflated. | Kai: ALMOST. STAGE FOUR. / Tom: WHAT'S THE DIFFERENCE? |
| 6 | wide, full width | Kai, now with a third eye open on his forehead, holds up a second sheet crammed with eyes, all looking towards Tom. The cat has a third eye too. Tom is shocked. | Kai: STAGE FOUR HAS UNCOUNTABLE EYES. / Tom: ...THEY'RE ALL LOOKING AT ME. EVEN YOUR NEW ONE. |

The monsters named are from a video game; the brief said to name them and draw none.

## Results

A **turn** is one reply from the model, which may hold several tool calls. On every turn the model re-reads its whole context, and Claude Code serves that from a cache: **cache read** is the sum of those re-reads over the run, and **cache written** is what was added to the cache. **Output** is what the model produced, its thinking included. **Final context** is the size of the context on the last turn.

### Fable 5.2

| | Spec | Typed SVG | Script |
|---|---|---|---|
| Agent time | 148 s | 289 s | 191 s |
| Turns | 11 | 3 | 3 |
| Tool calls | 14 | 4 | 4 |
| Rounds of looking | 3 | 1 | 1 |
| Output tokens | 12,081 | 28,360 | 18,420 |
| Cache written | 116,220 | 109,276 | 99,253 |
| Cache read | 958,142 | 148,728 | 148,800 |
| Final context | 116,222 | 109,278 | 99,255 |
| Written by the model | 7.7 KB | 19.2 KB | 18.8 KB |
| Final SVG | 133 KB | 19 KB | 91 KB |

### Sonnet 5.5

| | Spec | Typed SVG | Script |
|---|---|---|---|
| Agent time | 107 s | 148 s | 189 s |
| Turns | 15 | 6 | 6 |
| Tool calls | 19 | 7 | 7 |
| Rounds of looking | 3, and one render repeated after a failed edit | 2 | 2 |
| Output tokens | 14,382 | 20,741 | 24,005 |
| Cache written | 112,510 | 103,754 | 109,138 |
| Cache read | 1,288,489 | 450,041 | 461,171 |
| Final context | 112,512 | 103,756 | 109,140 |
| Written by the model | 7.3 KB | 18.8 KB | 14.6 KB |
| Final SVG | 124 KB | 19 KB | 105 KB |

Input that missed the cache was 6 to 30 tokens a run, and is left out.

### Rendering

| Step | Time |
|---|---|
| `comicspec render` to SVG | 0.25 s |
| `comicspec render` to PNG | 0.37 s |
| Running a script to SVG | 0.03 to 0.05 s |
| `rsvg-convert`, SVG to PNG | 0.15 to 0.18 s |

### A weighted cost

The four kinds of token are priced differently. As an illustration only, this table weights a cache read at 0.1 of an input token, a cache write at 1.25 and an output token at 5. Those ratios are an assumption, not either model's price list; check the current prices before relying on them.

| | Spec | Typed SVG | Script |
|---|---|---|---|
| Fable 5.2 | 301,000 | 293,000 | 231,000 |
| Sonnet 5.5 | 341,000 | 278,000 | 303,000 |

About 93,000 of each figure is the cost of caching the 74,000 tokens every agent starts with (see below).

## Findings

**The spec route writes the least and re-reads the most.** Its output was 12,000 to 14,000 tokens, against 18,000 to 28,000 for the other routes. It also took 11 to 15 turns where they took 3 to 6, and each turn re-reads the context, so it read three to six times as many cached tokens.

**Those two roughly cancel.** On the weighted cost no route is clearly cheaper: the six runs fall between 231,000 and 341,000, and the order of the routes differs between the two models.

**About 74,000 tokens of every run is the harness.** Each agent starts with that much context before it reads the brief: Claude Code's own prompt and tool definitions. It is the same for every route. Fable's typed SVG run shows it: its two later turns read 148,728 cached tokens between them.

**Final context says little about cost.** Claude Code reports one token figure for a finished agent, and in all six runs it is within 1% of the final context. It came to 100,000 to 117,000 whatever the route, because most of it is the fixed start and the rest is what the agent read and wrote once. An earlier version of this page gave that figure as each run's tokens.

**The spec is the quickest to write.** It was the fastest route on both models, though its agent read the documentation first and used all three rounds. A spec is under half the size of the SVG or the script for the same strip.

**Rendering is free.** Every render step takes under half a second, against two to five minutes of model time.

**Only the spec route got a second opinion.** The renderer's lettering lint named problems the agents then fixed or left: Fable's spec ended with no warnings, Sonnet's with one, a tail ending on Kai's head in panel 2. The other routes have no such check, and their agents stopped after one or two looks.

**The drawings differ in kind.** The spec route draws the project's own figures, with heads that turn, and can't draw what the renderer lacks: both spec agents sat Tom on an office chair, and placed the third eyes by coordinates over the figure. The typed SVG and the script draw front-on cartoon figures of their own, and were free to add an armchair, coloured rooms and a sunburst. A script makes repetition cheap: the scripts put 141 and 72 eyes on the last sheet, the typed files 59 and 48.

**Each route failed differently.** Sonnet's spec hid Kai behind the sheet he holds. Sonnet's script put the last panel's two balloons in the wrong reading order. Fable's typed SVG drew crossed arms that barely read as arms.

## Limits

- One run per route and model. A gap of 10 to 20% may be noise, in tokens, time or weighted cost.
- One strip, six panels, two characters. A strip that needs scenery the renderer lacks would cost the spec route more, or stop it.
- The spec agents ran from outside the repository, where `from: kai` doesn't resolve. Each lost a render to that and wrote the cast keys into the spec.
- The cap of three rounds stopped the spec agents early. None of the six strips was finished to the standard of the one in the gallery, which took many more rounds with a person reading it.
- The drawings were judged by one reader looking at each page once, with no checklist set beforehand.
- A subagent's fixed start is a cost of this harness. Run another way, the same routes would start from a different size.
