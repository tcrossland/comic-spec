# Brief: *El estilo de… / In the Style Of…*

Draw the comic strip described here as one SVG file. You write the SVG markup yourself, by hand: no drawing
tool, no image generator, no template. You have one attempt, and the file is kept as you write it.

## The strip

Six panels, two to a row, read left to right and top to bottom. Every panel shows the same office from the same
viewpoint: a desk with a laptop on it, a window with a blind, a print on the wall. Nobody moves much. What
changes from panel to panel is the way the picture is drawn, and that is the joke: the office is redrawn in a
different genre of comics each time, and the people in it notice.

### Cast

- **Lucía** sits at the desk on the left, at the laptop. Long red-brown hair, green eyes, a red top. She speaks
  Spanish.
- **Claudia** is an AI and has no body: she is a small round pink face on the laptop's screen. She writes in
  English. Her lines are chat messages, not speech: a rounded rectangle, sentence case, a plain sans-serif.
- **Tom** stands at the right of the desk with a mug in his hand. Short brown hair, a navy jumper. He speaks
  English.

### Panels

1. **Plain colour, a clean even outline.** The strip's ordinary look.
   Lucía: "CLAUDIA, DIBÚJANOS EN EL ESTILO DE--" (she is cut off before the name).
   Claudia: "I don't copy an artist's style. I can do a genre."
2. **Black-and-white manga:** no colour, dot screentone for the greys.
   Lucía, delighted: "¡OTRA VEZ!"
   Tom, looking up at his own hair: "WHY IS MY HAIR *DOTS*?"
3. **Noir:** greys and one accent colour, half of each figure in solid black shadow, lit from the window.
   A narration box: "Era un martes como cualquier otro."
   Tom: "IT'S *THURSDAY*."
4. **Clear line, as in a Franco-Belgian album:** flat colour, every outline one fine even width, no shading,
   dots for eyes. Tom's hair has become a blond quiff.
   Lucía: "MEJOR. PERO PARECEMOS BELGAS."
   Tom: "I FEEL LIKE I SHOULD OWN A SMALL DOG."
5. **Pen hatching, as in an underground comic:** colour, with shadows built from hatched and cross-hatched pen
   strokes. Tom looks tired.
   Tom: "NOW I LOOK LIKE I HAVEN'T SLEPT SINCE 1968."
   Lucía: "VALE, VALE. ¿Y *TU* ESTILO, CLAUDIA?"
6. **Plain colour again, exactly as panel 1.** Lucía is unimpressed; Tom smirks.
   Claudia: "The default. Nobody asks for it by name."

### Lettering

Speech is in capitals in a comic lettering face, in balloons with a tail towards the speaker's mouth. `--`
marks a line cut off. A word between asterisks is emphasised, in bold italic: don't draw the asterisks. The
narration box in panel 3 is a rectangle with sentence-case italic text. Claudia's chat messages are as
described under Cast. Keep each line in the language it is given in, and keep the words as given.

## Output rules

- One standalone SVG file, with `viewBox="0 0 1216 1060"`, `width="1216"` and `height="1060"`.
- Plain SVG only: no `<foreignObject>`, no `<script>`, no event-handler attributes, no animation, no `<image>`
  and no raster data of any kind, no links (`<a>`).
- Nothing is fetched from a URL, with one exception: fonts, through a single `@import` in a `<style>` element
  from `https://fonts.googleapis.com/`, and only from these families: Kalam, Comic Neue, Bangers, Fraunces,
  Atkinson Hyperlegible Next.
- A `<title>` and a `<desc>` saying what the strip shows.
- Draw your own version. The genres are genres: don't copy a particular artist's or series' characters,
  costumes, logos or panels. In panel 4 the hair is the whole of the allusion; draw no dog and no costume.
