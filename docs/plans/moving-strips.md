# Plan: moving strips   (approved 2026-12-31)

**Status:** approved, set aside on 2026-12-31 until `docs/plans/crowd-scene.md` is done. No stage started; Stage 1 of 6
comes first. Video as an output is [ADR 0007](../design/0007-video-output.md).

## Goal
A strip renders to a video in which its panels are acted out: figures move between poses, balloons appear in turn and
the speaker's mouth moves. Any existing strip renders to one with no new keys, and a `motion:` block directs a panel
further.

## Out of scope
- Sound.
- Moving props and backgrounds, beyond the motion some already have.
- Walking: a figure can slide, but its legs have no gait.
- Insets and chat screens that change during a panel. They show as printed.
- Interpolated turns for cephalopods and AI cast members. They hold their pose, and their own effects run.

## Design

### Motion says what is different before the printed panel
The panel's own keys are where it ends. Each beat says how a figure differs **until** a time, after which it moves on
to the next beat, or to the printed panel after the last one.

```yaml
- camera: [325, 250, 1.05]
  figures:
    - {who: tom, pose: wave}
    - {who: lucia, pose: wave, mood: delighted}
  balloons:
    - {text: "¡ADIÓS, TOM!", at: [.72, .16], speaker: lucia}
  motion:
    seconds: 5
    figures:
      tom:
        - {until: .5, pose: null}                                  # arms down, then the wave
      lucia:
        - {until: 1.4, pose: null, mood: null, yaw: 38, hyaw: 62}  # looking at the picture
        - {until: 2.2, pose: null, mouth: smile}                   # turned round, not yet waving
    balloons:
      - {from: 2.6}
```

- A key a beat leaves out has its printed value, so nothing is written twice.
- The figures, lettering and camera end as printed, with nothing to keep in step by hand. A prop or effect that moves
  by itself ends where its own animation does: a hovercraft that falls has sunk, though the PNG shows it before.
- `over` is how long the move out of a beat takes, 0.5 s unless given. The next `until` can't come before it ends.
- `figures` is keyed by a figure's `id`, or its `who`, as tails already are. `camera` takes beats too:
  `camera: [{until: 1, at: [300, 220, 2]}]`.
- `balloons` and `captions` go by place, as they do under `mobile:`.

### How each kind of key moves

| Keys | Between two beats |
|---|---|
| `x`, `y`, `s`, `tilt`, `pitch`, `lean`, `degrade`, the camera | eased from one number to the other |
| `yaw`, `hyaw` | eased the shorter way round; the head leads and the body follows 0.12 s later |
| `armA`, `armB`, from `pose` or given | `pose` is worked out first, for the way the figure faces in that beat; then each angle is eased, with the elbow bent on the way up |
| `legA`, `legB` | eased when both beats give angles, or both give a leg posed in the body; one of each is refused |
| `eyes`, `brows`, `mouth`, `mood`, `gaze`, hands, `hold` | switched, part of the way through the move |
| a mood's `lean`, `pitch`, `hyaw` and `tilt` | eased, as those keys are when given |
| any other key: hair, clothes, `shape`, `kind`, `style`, `outline`, `emit`, `thinking` and the rest | refused in a beat |

A figure with `dissolve` can't turn or change its face in a beat, and neither blinks nor moves its mouth. Its dots are
sampled along its edges, so a change of outline deals them again and the figure sparkles: one degree of turn moved all
but 17 of 163, and a new mouth moved 87 of the 188 in *Reunión*'s fourth panel. Its arms can move. `double`'s glints
are sampled in the same way, and Stage 3 measures them.

### Acting that comes without asking
The trial's first version moved from pose to pose and looked mechanical. These fixed it, so they are the default:

- a `wave` waves while it is held, and comes to rest on the printed pose;
- a lifted arm bends at the elbow;
- the body leans slightly into a gesture;
- the chin dips half way through a head turn;
- everyone with open eyes blinks every few seconds, at times drawn from a seed, so a render repeats exactly. No blink
  starts in a panel's last half second.

`acting: false`, on a panel or on `page`, turns all of this off, and the talking below with it.

### Balloon timing
- The first balloon appears at 0.5 s. Each next one waits until the one before has been read. All stay to the end.
- Reading time is 1.2 s, or a second for every 15 characters if that is longer, plus 0.3 s. Captions count in the
  same way.
- `from` sets a balloon's time by hand, and those after it follow on.
- A balloon grows from its tail's tip in 0.25 s. The tip is aimed at the printed mouth's place on the head, so it
  follows the head but doesn't shake as the mouth moves.
- A speaker's mouth moves for the reading time of a `speech`, `small`, `burst` or `dashed` balloon, then takes the
  mouth its beat or the panel gives it. A thought, a chat balloon and an off-panel voice move no mouth.
- A panel lasts until 0.7 s after its last balloon is read, 0.9 s after its last beat's move ends, or the end of its
  longest prop or effect animation, whichever is latest, and at least 2 s.
- `seconds` sets the length by hand, up to 60. It is refused when a beat's move or a prop's or
  effect's animation ends, or a balloon appears, after it. A balloon that appears in time but has less than its
  reading time gets a lint warning, not an error.

By these rules the 48 strips in `specs/` would run for a median of 26 s, from 11 to 63 s, before
counting props' animations. The reading speed is a starting guess, to be judged by watching in Stage 4.

### Motion that props already have
A frame is a still, and a still shows SVG animation at its first value, so today's spinners, molten metal and falling
hovercraft would freeze. `motion.py` writes every one of those animations, so a function beside it can work out each
one's value at a given time. A panel's clock starts at 0 when the panel does.

---

## Stage 1 — a frame at a time   [not started]
- [ ] `motion.sampled(svg, t)`: the SVG with each animation replaced by its value at `t` (`values`, `from` and `to`,
      `begin`, repeats, `discrete`, a held end, an added transform) — files: `src/comicspec/motion.py`. A rendered
      `begin` is a list, `0s;panel8.click`, of which only the times count
- [ ] One panel alone, drawn from the strip's own layout: its number, its outline, its page layers — files:
      `src/comicspec/spec.py`. The trial's `alone` won't do: it renumbers the panel, so 21 of the 269 panels raise (all of
      *A dormir*, *Hielo* and *Nueve*, whose page layers name panels), and it squares off slanted ones
- Acceptance: every panel of every spec, drawn alone, matches its crop of the whole page; `sampled(svg, 0)` draws every
  example as its PNG does; tests for each attribute, checked against a browser at three times for *Cargando*, *Three
  hovercraft* and *Retirada*. Every example is byte-identical.
- Model: Sonnet 5.6. The rules are SMIL's and each has a right answer to test. Opus 5.6 if the browser disagrees in
  ways the tests can't explain.

## Stage 2 — video output   [not started]
- [x] ADR 0007 accepted; the "Output" invariant in `CLAUDE.md` says so
- [ ] `render -o x.mp4` or `.webm`, with `--panel N` for one panel: every panel in turn, held for its reading time,
      at 24 frames a second and 1080 px square — files: `src/comicspec/video.py`, `src/comicspec/cli.py`
- [ ] The reading-time and panel-length rules above, as functions Stage 4 goes on to use
- [ ] Panels only: neither the title nor a `caption:` beneath the panels is shown
- [ ] A clear error with no `ffmpeg`; frames that match the one before are drawn once
- [ ] A test that no example's frames flash more than three times in any second (ADR 0007), run again in Stages 3 and 4
      as figures begin to move
- [ ] README and `docs/spec-format.md`; the changelog
- Acceptance: *Retirada* renders whole; `ffprobe` gives the size, rate and length expected; colours in a frame match
  the PNG's to the eye, side by side. Tests that need `ffmpeg` skip without it, and CI installs it.
- Model: Sonnet 5.6. The trial script holds the working command.

## Stage 3 — `motion:` for figures and the camera   [not started]
- [ ] Beats read and checked, each key as `.claude/rules/spec-inputs.md` asks — files: `src/comicspec/acting.py`
- [ ] A panel at time `t`, by the table above, and the default acting with `acting: false`
- [ ] The schema, `docs/spec-format.md`, the changelog
- [ ] The trial's panel written as `motion:` in `specs/retirada.yaml`; then `scripts/motion_test.py` and its test go
- Acceptance: figures, lettering and camera are as printed in the last frame of every panel, for every spec; no angle
  moves more than a set amount between frames; refusals tested; every example is byte-identical. The maintainer watches
  the panel beside the trial's.
- Model: Opus 5.6. This is where the format is fixed, and where a wrong rule spreads to every strip.

## Stage 4 — balloons and talking   [not started]
- [ ] Balloons in order, `motion.balloons` and `motion.captions`, growing balloons, moving mouths
- [ ] A lint warning when `seconds` or `from` leaves a balloon less than its reading time
- Acceptance: tests for order, `from`, the kinds that move no mouth and a tail tip that keeps still while its speaker
  talks. The maintainer watches three strips, one of them long, and settles the reading speed.
- Model: Sonnet 5.6 for the rules, once Stage 3's shape exists. The speeds are the maintainer's to judge.

## Stage 5 — turns that don't jump   [not started]
A turning body's shapes change places, or come and go, at four angles either way. Measured on Lucía, half a degree at a
time:

| About | What changes |
|---|---|
| 5° | the far arm goes from in front of the body to behind it, and darkens |
| 17° | the legs change order |
| 78° | one ink line on the body goes |
| 102° | the arms change places for the back view |

- [ ] The head's seven angles either way (14° to 104°: ears, hair, blush, the far eye) stepped through the same way, and
      each one that shows as a jump listed
- [ ] In frames only, one change for each turn in place of several: the arms keep their order until the body passes
      straight on, then swap once
- [ ] A test that turns each cast member and fails on a one-frame flash
- Acceptance: the trial's turn stepped through a frame at a time at full size with no flash. Every example is
  byte-identical, since stills keep today's rule.
- Model: Opus 5.6. It turns on looking, in the renderer's most tangled function.

## Stage 6 — a whole strip   [not started]
- [ ] `motion:` for all ten panels of *Retirada*, foundry included
- [ ] Its gallery page plays the video, built with the site: controls, no autoplay, the alt text beside it
- [ ] `docs/lettering.md` gains what was learned about timing; what is still missing goes to the backlog
- Acceptance: the maintainer watches it through. The site builds with `--strict`, with and without `ffmpeg`.
- Model: Opus 5.6. It is directing and judging by eye.

The model for each stage is a judgement from what the stage asks for, not from a measured run.

---

## Deviations
- 2026-12-31 — review: thorough, cc78655..a1a84b1, 301 s, 149,017 tokens, 4 Warnings, 5 Suggestions, all about
  text and corrected but for the one marked left. `/code-review high` before it found the first two.
  - Warning · docs/plans/moving-strips.md · last frame can't be as printed where a prop's animation holds
  - Warning · docs/plans/moving-strips.md · a too-short panel both refused and only warned about
  - Warning · docs/plans/moving-strips.md · the trial's one-panel page fails on 21 of 269 panels
  - Warning · docs/plans/moving-strips.md · blinks and talking make a dissolving figure sparkle
  - Suggestion · docs/design/0007-video-output.md · the flash limit had no step or test
  - Suggestion · docs/plans/moving-strips.md · keys the table leaves out, and where `acting` goes
  - Suggestion · docs/plans/moving-strips.md · Stage 2 needs the reading time Stage 4 built
  - Suggestion · CLAUDE.md · invariant leaves out two of ADR 0007's rules; left, since it cites the ADR
  - Suggestion · docs/plans/moving-strips.md · `begin` is a list in rendered output
- 2026-12-31 — review: light re-run, a1a84b1..71193f1, 23 s, 52,049 tokens, 1 Warning, corrected as it suggested
  - Warning · docs/plans/moving-strips.md · `seconds` could still cut a prop's animation short

## Decisions
- 2026-12-31 — Beats say what comes before the printed panel, with `until` — because the panel then stays the one
  place its final pose is written, and the last frame's pose can't drift from it. Keyframes with a time and a full pose were
  the alternative: they repeat the panel's keys, and a change to one is missed in the other.
- 2026-12-31 — Frames are drawn from the spec and joined, not SVG animation — because a turning figure's shapes come
  and go (ADR 0007).
- 2026-12-31 — Video output comes before the `motion:` keys — because every later stage is judged by watching.
- 2026-12-31 — Video is an accepted output (ADR 0007) — by the maintainer.
- 2026-12-31 — One panel at a time fills the frame, whole and centred on the page's background, with a cut between
  panels — because lettering then stays readable on a phone. The whole page, each panel playing in turn, was the
  alternative: at 1080 px wide its lettering is smaller than on the page.
- 2026-12-31 — A strip with no `motion:` still blinks and talks — so that every strip gives a video worth watching.
  `acting: false` turns it off for a panel or a page.

## Corrections
(none yet)
