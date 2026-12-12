# Three ways to have a model draw a strip

A language model can produce a comic strip by writing a comicspec spec, by typing SVG directly, or by writing a program that emits SVG. This page records what each route cost in time and tokens for one strip, measured on 2026-12-12 in two benchmarks:

- [Agents at work](#what-was-measured): one agent per route on three models, free to read, render, look and fix.
- [The model alone](#the-model-alone): one call per strip on four models, with no tools and a fixed prompt, and then one call to repair it.

In short: a spec is the cheapest thing to write and the hardest to get right unseen. An agent that can look at its render pays for the spec route in turns, so no route is clearly cheaper there. A model that can't look draws a much better strip as SVG or a script, in a file three to six times the size. Rendering time doesn't matter on any route.

## What was measured

Each run was one agent, started fresh with the same brief and no sight of any earlier answer, working on one of three routes:

| Route | What the model writes | What draws it |
|---|---|---|
| Spec | a comicspec YAML spec | `comicspec render` |
| Typed SVG | the SVG markup itself, with no generator or template | nothing: the file is the drawing |
| Script | a Python program, standard library only | the program, which emits the SVG |

Every agent rendered its strip to a PNG, looked at it, and was allowed at most three rounds of looking and fixing. The spec agent could read this project's documentation and other strips' specs, and use only what the renderer already has. The other two were given the brief and nothing else.

The models were Claude Fable 5.2 (`claude-fable-5-2`), Claude Sonnet 5.5 (`claude-sonnet-5-5`) and Claude Haiku 5.5 (`claude-haiku-5-5`), each run as a subagent in Claude Code. The renderer was comicspec at commit `6a86772` (after 0.19.0).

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

### Haiku 5.5

| | Spec | Typed SVG | Script |
|---|---|---|---|
| Agent time | 160 s | 120 s | 235 s |
| Turns | 18 | 5 | 4 |
| Tool calls | 18 | 5 | 4 |
| Rounds of looking | 3 | 1 | 1 |
| Output tokens | 32,091 | 25,759 | 53,003 |
| Cache written | 142,695 | 105,529 | 132,804 |
| Cache read | 1,929,411 | 356,621 | 280,239 |
| Final context | 142,697 | 105,531 | 132,806 |
| Written by the model | 4.2 KB | 13.8 KB | 14.2 KB |
| Final SVG | 110 KB | 14 KB | 43 KB |

Input that missed the cache was 6 to 36 tokens a run, and is left out.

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
| Haiku 5.5 | 532,000 | 296,000 | 459,000 |

About 87,000 to 93,000 of each figure is the cost of caching the 69,000 to 74,000 tokens every agent starts with (see below).

## Findings

**On Fable and Sonnet, the spec route writes the least and re-reads the most.** Its output was 12,000 to 14,000 tokens, against 18,000 to 28,000 for the other routes. On all three models it took 11 to 18 turns where the others took 3 to 6, and each turn re-reads the context, so it read three to seven times as many cached tokens.

**Those two roughly cancel on Fable and Sonnet.** On the weighted cost their six runs fall between 231,000 and 341,000, and the order of the routes differs between the two.

**The spec route was Haiku's dearest and its weakest.** Haiku's spec run produced more output than its typed SVG (32,000 tokens against 26,000), took 18 turns, and cost 532,000 on the weighted scale, the most of the nine runs. Its strip was also the poorest of its three (see below).

**About 69,000 to 74,000 tokens of every run is the harness.** Each agent starts with that much context before it reads the brief: Claude Code's own prompt and tool definitions. It is the same for every route. Fable's typed SVG run shows it: its two later turns read 148,728 cached tokens between them.

**Final context says little about cost.** Claude Code reports one token figure for a finished agent, and in all nine runs it is within 1.5% of the final context. It came to 100,000 to 143,000 whatever the route, because most of it is the fixed start and the rest is what the agent read and wrote once. An earlier version of this page gave that figure as each run's tokens.

**The spec is the quickest to write on Fable and Sonnet.** It was their fastest route, though its agent read the documentation first and used all three rounds. Haiku's typed SVG was quicker than its spec. A spec is under half the size of the SVG or the script for the same strip.

**Rendering is free.** Every render step takes under half a second, against two to five minutes of model time.

**Only the spec route got a second opinion.** The renderer's lettering lint named problems the agents then fixed or left: Fable's spec ended with no warnings, Sonnet's with one, a tail ending on Kai's head in panel 2, and Haiku's with one, a tail ending on Tom's head in panel 6. The other routes have no such check, and their agents stopped after one or two looks.

**The drawings differ in kind.** The spec route draws the project's own figures, with heads that turn, and can't draw what the renderer lacks: the spec agents sat Tom on an office chair, and placed the third eyes by coordinates over the figure. The typed SVG and the script draw front-on cartoon figures of their own, and were free to add an armchair, coloured rooms and a sunburst. A script makes repetition cheap: Fable's and Sonnet's scripts put 141 and 72 eyes on the last sheet, their typed files 59 and 48. Haiku's two put about 40 each, the typed file by tiling one eye with an SVG `<pattern>`.

**Each route failed differently.** Sonnet's spec hid Kai behind the sheet he holds. Sonnet's script put the last panel's two balloons in the wrong reading order. Fable's typed SVG drew crossed arms that barely read as arms. Haiku's spec drew plain dots for eyes, nine of them on the last sheet, left the cat with two eyes, and put a balloon over Tom's face in panel 5.

## Limits

- One run per route and model. A gap of 10 to 20% may be noise, in tokens, time or weighted cost.
- One strip, six panels, two characters. A strip that needs scenery the renderer lacks would cost the spec route more, or stop it.
- The spec agents ran from outside the repository, where `from: kai` doesn't resolve. Each lost a render to that and wrote the cast keys into the spec.
- The cap of three rounds stopped the spec agents early. None of the nine strips was finished to the standard of the one in the gallery, which took many more rounds with a person reading it.
- The drawings were judged by one reader looking at each page once, with no checklist set beforehand.
- Haiku's runs were made some hours after the other two models', on the same day.
- A subagent's fixed start is a cost of this harness. Run another way, the same routes would start from a different size.

## The model alone

The first benchmark measures an agent: most of its tokens are the harness's fixed start and the context it re-reads each turn, and the spec agent chose for itself how much documentation to read. This second benchmark takes both away. Each run is one call to the model with a fixed prompt and no tools, so the model reads nothing, takes one turn, and never sees its drawing.

### Method

`scripts/model_bench.py` makes the calls and draws what comes back; the brief, the short card and the checklist are beside it in `scripts/model_bench/`. It needs the `claude` command, signed in, and `rsvg-convert`. Every call is billed to that account: the 48 first calls took about 55 minutes, four at a time, and the 43 repairs about 10, and Claude Code put them at about US$29 and US$16. The script route runs each program a model wrote, with network access and no sandbox.

The output folders must be outside the repository, where a spec finds no cast files and a call doesn't start below the project's own instructions; the script refuses a folder inside it. Run from the repository's root:

```bash
.venv/bin/python scripts/model_bench.py run ~/model-bench/run
.venv/bin/python scripts/model_bench.py repair ~/model-bench/run ~/model-bench/repair
.venv/bin/python scripts/model_bench.py shuffle ~/model-bench/judge ~/model-bench/run ~/model-bench/repair --key ~/model-bench-key.json
```

- **One call per run.** The model gets a one-sentence system prompt and one message, and replies with one file in a code block. A script extracts the file, renders it and checks it. The calls were made with Claude Code 2.1.341 in its non-interactive mode, with tools, settings, skills and MCP servers switched off; a one-word prompt sent that way uses about 860 input tokens, which is all the harness adds.
- **Four routes.** Typed SVG and the script as above, each given the task and [the brief](#the-brief). The spec route twice, with different reference material in the prompt: a **short card** written for the purpose (one example spec of another strip, scene space and the camera, the figure keys, the four props the strip needs, the `shape` prop and the balloon keys: about 2,700 tokens with the cast entries), or the **full docs**, the whole of [the spec format](spec-format.md) and [the lettering rules](lettering.md) (about 46,600 tokens). Both spec prompts also give the two characters' looks as cast entries.
- **Four models**: Haiku 5.5, Sonnet 5.5, Opus 5.5 (`claude-opus-5-5`) and Fable 5.2, each at its default thinking effort.
- **Three runs** of each route on each model: 48 calls.
- **A checklist written before any strip was looked at**, twelve yes-or-no items judged from the PNG: the panel grid; Kai showing a sheet to a seated Tom; the small sheet's eyes reading as eyes; no face covered; every balloon whole; tails at the right speakers; the last sheet crammed with thirty or more eyes; Kai's third eye; the cat's third eye; Tom alarmed; the two heads of hair; and the room's props. Each strip also got an overall mark from 1 (broken) to 5 (could be published as it is).
- **Two judges**, Opus 5.5 and Sonnet 5.5, each a Claude Code subagent given a folder made by `shuffle`: the strips unlabelled and in its own random order, with the brief and the checklist. Scores below are the mean of the two.

### What a single call cost

Medians of three runs. **Output** includes thinking; **the file** is output less thinking. Input is the whole prompt: 4,400 tokens with the short card, 48,400 with the full docs, 1,700 for typed SVG and 1,800 for the script.

| Output tokens | Haiku | Sonnet | Opus | Fable |
|---|---|---|---|---|
| Spec, short card | 24,762 | 13,709 | 10,144 | 13,330 |
| Spec, full docs | 2,043 | 12,811 | 14,526 | 15,557 |
| Typed SVG | 31,776 | 39,576 | 63,503 | 37,194 |
| Script | 72,944 | 36,537 | 57,277 | 35,489 |

| The file, in tokens | Haiku | Sonnet | Opus | Fable |
|---|---|---|---|---|
| Spec, short card | 3,046 | 3,987 | 3,963 | 3,979 |
| Spec, full docs | 2,043 | 3,037 | 4,887 | 3,647 |
| Typed SVG | 9,282 | 13,717 | 24,546 | 16,621 |
| Script | 10,607 | 11,528 | 17,442 | 13,023 |

| Time in the API | Haiku | Sonnet | Opus | Fable |
|---|---|---|---|---|
| Spec, short card | 107 s | 104 s | 96 s | 142 s |
| Spec, full docs | 9 s | 96 s | 142 s | 170 s |
| Typed SVG | 135 s | 289 s | 599 s | 372 s |
| Script | 296 s | 277 s | 562 s | 371 s |

### What it drew

**Rendered** is how many of the three runs produced a strip. The score is over those that did, out of 11: the judges disagreed on the panel grid in nearly half the strips, including ones that plainly have it, so that item is left out here.

| Rendered, and checklist of 11 | Haiku | Sonnet | Opus | Fable |
|---|---|---|---|---|
| Spec, short card | 3: 5.7 | 3: 5.7 | 3: 7.7 | 2: 8.0 |
| Spec, full docs | 0 | 2: 5.0 | 3: 7.5 | 3: 7.8 |
| Typed SVG | 3: 8.3 | 3: 11.0 | 3: 11.0 | 3: 10.8 |
| Script | 3: 10.8 | 2: 10.2 | 3: 10.8 | 3: 11.0 |

| Over all four models | Rendered | Checklist of 11 | Overall, 1 to 5 |
|---|---|---|---|
| Spec, short card | 11 of 12 | 6.6 | 2.5 |
| Spec, full docs | 8 of 12 | 7.0 | 2.6 |
| Typed SVG | 12 of 12 | 10.3 | 4.1 |
| Script | 11 of 12 | 10.8 | 4.3 |

### One call to repair a spec

Each of the 24 specs then went back to its model once, in a fresh call holding the first call's prompt, the spec, and what the renderer said about it: the error, or the lettering lint's warnings. The 19 that had rendered went back a second way too, with the rendered PNG in the message as well. Both judges scored the repairs and the 19 first renders together, unlabelled, so these scores are out of 12 and from a different sitting than the table above.

| | Rendered | Lint warnings | Checklist of 12 | Overall, 1 to 5 |
|---|---|---|---|---|
| First call | 19 of 24 | 37 | 8.1 | 2.8 |
| Repair from text | 24 of 24 | 6, on the same 19 | 7.7 | 2.7 |
| Repair from text and the picture | 19 of 19 | 4 | 9.4 | 3.4 |

| Checklist of 12 | Haiku | Sonnet | Opus | Fable |
|---|---|---|---|---|
| First call | 7.2 | 7.0 | 8.8 | 8.7 |
| Repair from text | 6.4 | 7.2 | 8.8 | 8.5 |
| Repair from text and the picture | 8.0 | 7.6 | 10.6 | 10.8 |

A repair call produced about 5,500 to 7,000 output tokens, some 1,700 to 2,700 of them thinking, in 40 to 60 s. The picture added about 1,700 input tokens.

### What the single calls show

**A spec is the cheapest file to write.** It comes to 2,000 to 5,000 tokens, against 9,000 to 25,000 for the SVG or the script. With the short card, the whole call takes a sixth to two fifths of the time on Sonnet, Opus and Fable; Haiku's took four fifths as long as its typed SVG.

**Most of the output is thinking.** Summed over each cell's three runs, thinking was 56 to 87% of output. Haiku thought the most and wrote the smallest files, though two of its full-docs runs did no thinking at all.

**Unseen, a spec draws the weakest strip.** Spec strips scored 6.6 to 7.0 of 11 where typed SVG and scripts scored 10.3 and 10.8. They lost their marks on placement: a face behind a balloon or an arm, the sheet beside Kai's hand, a third eye missing or off the forehead, a last sheet with a handful of eyes. A model writing SVG or a script sets every coordinate itself. A model writing a spec has to predict where the renderer will put a head.

**The spec route is where runs fail.** Five of the six runs that drew nothing were specs: an invalid key, a speaker named who isn't in the panel, a panel count that didn't match the layout, a cast file that wasn't there, a YAML anchor in the wrong place. The sixth was a bug in a Sonnet script.

**The full documentation bought nothing over the short card.** It is eleven times the input, scored the same, and failed more often: 4 of 12 against 1 of 12. Haiku failed all three with it, twice replying in under ten seconds with no thinking.

**The model matters most on the spec route.** Opus and Fable scored about two points above Haiku and Sonnet there. Scripts were near the top of the scale on all four.

**Errors and lint can be repaired from text.** Every spec that had failed rendered after one repair call, and warnings on the others fell from 37 to 6. The drawing didn't improve: the lint sees balloons and tails, not a covered face or a missing eye, and the five rescued strips drew poorly (5.7 of 12).

**The picture is what improves the drawing.** With the PNG in the message, 16 of 19 strips scored higher and one lower. Opus and Fable gained about two points, Haiku and Sonnet under one. Most of the gain was the third eyes: the stricter judge passed Kai's on none of the 19 first renders and on 11 of the repairs. The crammed sheet stayed as it was, passing on 4 of 19 before and after.

**A spec and one look still trails the other routes' first try.** Opus and Fable reached about 10.7 of 12 for some 17,000 to 22,000 output tokens over two calls. Their typed SVG and scripts scored about 11 of 11 in one call, for 35,000 to 64,000.

### Limits of the single calls

- Three runs per cell, on one strip. Neighbouring cells can't be told apart.
- Both judges were also models under test. They agreed on 94% of the eleven items in the first sitting and 85% of the twelve in the second, where Opus was much the stricter on covered faces and on Kai's third eye. Both put the three repair columns in the same order.
- The two sittings were judged apart, on scales of 11 and 12, so comparing a repaired spec with a typed SVG or a script is approximate.
- The short card was written by someone who knew the strip, and names the props it needs. A card for another strip would have to be written again.
- The card's example spec hadn't been rendered before the runs. Its layout declared three panels and listed two, which has since been corrected, and it draws a sheet of paper over a figure, not in a hand, which may have taught the placement the spec strips lost marks for.
- The full docs grew by about 600 tokens during the first sitting, when an unrelated prop was documented.
- One repair call only. The first benchmark allowed three rounds of looking, and nothing here says where further rounds stop paying.
- Thinking effort was each model's default, and the models' defaults may differ.
- The first calls were measured before the script took its present form. It now also keeps each call's prompt, which a repair reuses; the measured repairs rebuilt theirs from the card and the docs as they then stood.
