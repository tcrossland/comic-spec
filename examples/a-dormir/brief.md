# Brief: *A dormir / Go to Bed*

Draw the comic strip described here as one SVG file. You write the SVG markup yourself, by hand: no drawing
tool, no image generator, no template. You have one attempt, and the file is kept as you write it.

## The strip

Ten panels over one Saturday, read left to right and top to bottom, in four rows on a near-black page
(`#141418`) with light panel borders:

- Row 1: panels 1, 2 and 3, about 42%, 33% and 25% of the width.
- Row 2: panels 4 and 5, about 60% and 40%.
- Row 3: panels 6 and 7, about 30% and 70%.
- Row 4: panels 8, 9 and 10, about 50%, 25% and 25%.

Everything is drawn in plain colour with a clean, even black outline.

### Cast

- **Kai**, ten years old and drawn small beside the adults: spiky dark brown hair, brown eyes, a green top and
  brown trousers. He speaks English to his dad.
- **Tom**, Kai's dad: short brown hair, a navy jumper, dark grey trousers. He speaks English to Kai and Spanish
  to the guide.
- **The cycling guide**, a man with short dark greying hair, a short beard, light brown skin, a yellow cycling
  jersey and black trousers. He speaks Spanish.
- **Three other riders** in the group, in red, teal and orange jerseys, seen only in panel 4.
- **Pip**, a tiny figure made of twigs: brown twig legs, body and arms, a round brown knot of wood for a head
  with two dot eyes, two small green leaves sprouting from the top of his head. He carries a yellow pencil
  taller than his body in one hand and a small red maraca in the other.

### Panels

1. **A road below a sierra**, a morning sky, grey-blue mountains, green fields, a dark road. The guide stands
   beside his red bike, pointing up the road. Kai stands slumped behind a blue bike, frowning, not in the mood.
   Caption: "Saturday started slowly."
   Guide: "¡VAMOS, KAI! ¡HASTA HOYO DE MANZANARES!"
   Kai, muttering (a small balloon, small letters): "DO I *HAVE* TO?"
2. **A café**: Tom sits back on a café chair at a small round table, eyes closed, relaxed, a small cup of
   coffee in his hand. On the table: a plate with a tostada con tomate (toast with a smear of red tomato), and
   his phone, lit and buzzing.
   Caption: "Meanwhile..."
   Sound effect by the phone: BZZT
3. **The phone's screen**, filling the panel: a messaging app. The guide's message on the left, beside a small
   picture of his face; Tom's answer on the right.
   Guide: "Kai tiene dolor de oído. Quiere parar."
   Tom: "¡Voy para allá!"
4. **The roadside at Hoyo de Manzanares**, the same sierra behind. Tom's silver estate car on the right, its
   tailgate open, a blue bike half inside. Tom, gritting his teeth and sweating, holds the bike's front wheel
   up over his head with both hands. Kai stands beside him holding one ear. Across the road, smaller, the whole
   cycling group waits beside their bikes: the guide with arms crossed, a rider with hands on hips, one
   sitting on the kerb with eyes shut, one frowning with arms crossed.
   Caption: "Hoyo de Manzanares. Very, very far. The whole group waited."
   Tom: "WHY DOES A BIKE HAVE SO MANY *CORNERS*?"
   Kai, small: "MY EAR..."
5. **Home, in the afternoon**: a living room with a daylight window. Tom stands in the doorway at the left,
   hands on hips. Kai sits cross-legged on the floor with a games console in both hands, facing a television
   whose screen is a pink glow.
   Tom: "HOW'S THE EAR?"
   Kai: "WHAT EAR?"
6. **A Caprese pizza** on a table between two plates, each with a slice: tomato, white mozzarella, green basil.
   Caption: "Kirby all afternoon. Pesto for lunch, Naruto after, and then the brave little Caprese pizza. Only
   two of them this time, so it didn't even have to stretch."
7. **After midnight**: the kitchen at night, a dark wall, a window with a moon, a wall clock at twenty past
   twelve, a lamp hanging over a long table and casting a cone of warm light. Kai and Tom sit across the
   corner of the table from each other, each drawing on a sheet of paper with a pencil. Kai is grinning; Tom
   is tired but smiling.
   Caption: "After midnight."
   Kai: "THEN THE NINJA GOES *KABOOM*!"
   Tom: "ONE MORE PAGE."
8. **Their page**, close up, filling the panel: a sheet of paper on the table with four hand-drawn panels in
   wobbly pencil and ink. A ninja in black with a red headband throwing a star, with a scribbled balloon; an
   explosion lettered KABOOM; a purple villain with a sly grin and a scribbled balloon; and the last panel
   empty except for a real, neatly lettered balloon with no tail, which nobody drew. In the bottom corner of
   that panel stands Pip, tiny, with his pencil and his maraca. Kai calls out from off the panel (a balloon
   whose tail runs to the panel's edge).
   Balloon nobody drew: "IT'S AFTER MIDNIGHT. EVEN NINJAS SLEEP."
   Kai, off panel: "PIP!"
9. **Pip, close up**, on the paper, eyes shut and mouth open in a yawn, shaking his maraca (a few shake marks
   beside it), the pencil held up in his other hand. One balloon, in italics, its tail to his mouth.
   Pip: "THE GUARDIAN SAYS HELLO. WE'LL TELL YOU EVERYTHING TOMORROW. BUT ONLY IF YOU SLEEP."
10. **Lights out**: the dark kitchen, the lamp off, moonlight through the window falling on the closed
    sketchbook on the table. Three Zs, small to large, rise from the sketchbook.
    Caption: "Goodnight, Kai."

### Lettering

Speech is in capitals in a comic lettering face, in white balloons with a tail towards the speaker's mouth.
Three periods mark a trailing line. A word between asterisks is emphasised, in bold italic: don't draw the
asterisks. Captions are rectangles in a pale cream with sentence-case italic text in a serif, at a panel's
corner. The phone's messages in panel 3 are screen text: rounded rectangles, sentence case, a plain
sans-serif. Keep each line in the language it is given in, and keep the words as given.

## Output rules

- One standalone SVG file, with `viewBox="0 0 1216 1330"`, `width="1216"` and `height="1330"`.
- Plain SVG only: no `<foreignObject>`, no `<script>`, no event-handler attributes, no animation, no `<image>`
  and no raster data of any kind, no links (`<a>`).
- Nothing is fetched from a URL, with one exception: fonts, through a single `@import` in a `<style>` element
  from `https://fonts.googleapis.com/`, and only from these families: Kalam, Comic Neue, Bangers, Fraunces,
  Atkinson Hyperlegible Next.
- A `<title>` and a `<desc>` saying what the strip shows.
- Draw your own version. Kirby and Naruto are only named in a caption: draw nothing from either. Pip is the
  strip's own character; draw him as described, not as any game's or film's character.
