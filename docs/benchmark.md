# Three ways to have a model draw a strip

A language model can produce a comic strip by writing a comicspec spec, by typing SVG directly, or by writing a program that emits SVG. This page records what each route cost in time and tokens for one strip, on two models, measured on 2026-12-12.

In short: the three routes cost about the same in tokens, the spec was the quickest to write on both models, and rendering time doesn't matter on any of them.

## What was measured

Each run was one agent, started fresh with the same brief and no sight of any earlier answer, working on one of three routes:

| Route | What the model writes | What draws it |
|---|---|---|
| Spec | a comicspec YAML spec | `comicspec render` |
| Typed SVG | the SVG markup itself, with no generator or template | nothing: the file is the drawing |
| Script | a Python program, standard library only | the program, which emits the SVG |

Every agent rendered its strip to a PNG, looked at it, and was allowed at most three rounds of looking and fixing. The spec agent could read this project's documentation and other strips' specs, and use only what the renderer already has. The other two were given the brief and nothing else.

The models were Claude Fable 5.2 and Claude Sonnet, both run as subagents in Claude Code. The renderer was comicspec at commit `6a86772` (after 0.19.0).

Tokens and agent time are the totals Claude Code reports for each agent. It gives one token figure per agent and doesn't split input from output. Render times are the mean of five runs on one macOS machine.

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

### Fable 5.2

| | Spec | Typed SVG | Script |
|---|---|---|---|
| Tokens | 117,091 | 109,958 | 99,946 |
| Agent time | 148 s | 289 s | 191 s |
| Tool calls | 14 | 4 | 4 |
| Rounds of looking | 3 | 1 | 1 |
| Written by the model | 7.7 KB | 19.2 KB | 18.8 KB |
| Final SVG | 133 KB | 19 KB | 91 KB |

### Sonnet

| | Spec | Typed SVG | Script |
|---|---|---|---|
| Tokens | 113,164 | 104,293 | 109,609 |
| Agent time | 107 s | 148 s | 189 s |
| Tool calls | 19 | 7 | 7 |
| Rounds of looking | 3, and one render repeated after a failed edit | 2 | 2 |
| Written by the model | 7.3 KB | 18.8 KB | 14.6 KB |
| Final SVG | 124 KB | 19 KB | 105 KB |

### Rendering

| Step | Time |
|---|---|
| `comicspec render` to SVG | 0.25 s |
| `comicspec render` to PNG | 0.37 s |
| Running a script to SVG | 0.03 to 0.05 s |
| `rsvg-convert`, SVG to PNG | 0.15 to 0.18 s |

## Findings

**Tokens hardly depend on the route.** All six runs fall between 100,000 and 117,000. What the model wrote is a small part of that: at a rough 3.5 bytes a token, 19 KB of SVG is about 5,500 tokens. Most of the total is context carried from one turn to the next, which every route pays.

**The spec is the quickest to write.** It was the fastest route on both models, though its agent read the documentation first and used all three rounds. A spec is under half the size of the SVG or the script for the same strip.

**Rendering is free.** Every render step takes under half a second, against two to five minutes of model time.

**Only the spec route got a second opinion.** The renderer's lettering lint named problems the agents then fixed or left: Fable's spec ended with no warnings, Sonnet's with one, a tail ending on Kai's head in panel 2. The other routes have no such check, and their agents stopped after one or two looks.

**The drawings differ in kind.** The spec route draws the project's own figures, with heads that turn, and can't draw what the renderer lacks: both spec agents sat Tom on an office chair, and placed the third eyes by coordinates over the figure. The typed SVG and the script draw front-on cartoon figures of their own, and were free to add an armchair, coloured rooms and a sunburst. A script makes repetition cheap: the scripts put 141 and 72 eyes on the last sheet, the typed files 59 and 48.

**Each route failed differently.** Sonnet's spec hid Kai behind the sheet he holds. Sonnet's script put the last panel's two balloons in the wrong reading order. Fable's typed SVG drew crossed arms that barely read as arms.

## Limits

- One run per route and model. A gap of 10 to 20% in tokens may be noise.
- One strip, six panels, two characters. A strip that needs scenery the renderer lacks would cost the spec route more, or stop it.
- The spec agents ran from outside the repository, where `from: kai` doesn't resolve. Each lost a render to that and wrote the cast keys into the spec.
- The cap of three rounds stopped the spec agents early. None of the six strips was finished to the standard of the one in the gallery, which took many more rounds with a person reading it.
- The drawings were judged by one reader looking at each page once.
