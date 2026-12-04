# Roadmap

## Strips still to make

All are self-referential takes on AI-generated art, in mixed Spanish and English.

1. **Prompt Engineering / Ingeniería de prompts.** The caption is the prompt and it grows every panel ("…but happier", "…not *that* happy", "…with normal hands") while the character shrinks into a corner. Wide, cinematic panels; the caption box eventually fills the frame.
2. **El portafolio / The Portfolio.** A human illustrator at a job interview is told her work "looks a bit too human": asymmetry, a visible pencil line, a hand hidden in a pocket. Idea borrowed from Maus's approach, not its imagery: the interviewers are drawn in one smooth, uniform style; she is the only figure with wobbly, hand-made line.
3. **Bucle / Feedback Loop.** A strict 3×3 grid (Watchmen-style rhythm). Each panel is a copy of the previous one, a little worse: proportions drift, details merge, line weights flatten. By panel nine the characters are pleasant blobs still saying perfectly fluent lines.
4. **El estilo de… / In the Style Of…** Exists on the design canvas as hand-built art; port it to a spec once figures support per-style renderers (see below).

## Renderer

- **Head pitch.** Heads only yaw and roll. Add pitch (looking up/down) by shifting feature latitudes and the cap line.
- **Hands.** Hands are circles. Add a few hand shapes (open, point, fist, hold) as small symbols oriented along the forearm.
- **Seated and crouching poses.** Legs are two straight segments; add hip rotation so thighs can come forward when seated.
- **Per-style renderers.** Today the figure has one line style. Add a `render` key (ligne claire, wobbly magazine line via SVG turbulence, hatched, kids' manga proportions) so In the Style Of… can be a spec.
- **Ears in near-profile** read a little large; scale them down as the head approaches 90°.
- **Auto-placement of balloons.** Balloons are placed by hand (`at:`). A first pass could place them in reading order in the largest empty region above the speaker, checking for tangents.
- **Text measurement.** Wrapping uses an average glyph width. Measure with the real font (fontTools) for tighter balloons.
- **Connectors** between balloons exist in `letter()` but aren't exposed in the spec yet.
- **Export.** Add PNG via `rsvg-convert` and a multi-page PDF.
