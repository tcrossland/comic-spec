# Artwork scans and traces

Artworks in the public domain that a strip quotes, by age or by their owner's dedication (see
[ADR 0003](../../../docs/design/0003-dedicated-artworks.md)): a scan, embedded in its SVG as a data URI (see
[ADR 0001](../../../docs/design/0001-embedded-artwork-scans.md)), or a trace of one, its colour blocks as layers of
vector paths (see [ADR 0002](../../../docs/design/0002-traced-artworks.md)). Every file here has an entry below
naming its source and licence; a test fails on a file without one. How a trace is made, and how to add one, is in
[the tracing guide](../../../docs/tracing.md).

## great-wave.jpg

- **Work:** Katsushika Hokusai, *Under the Wave off Kanagawa (Kanagawa oki nami ura)*, also known as *The Great Wave*,
  from the series *Thirty-six Views of Mount Fuji*, c. 1830–32, woodblock print.
- **Source:** The Metropolitan Museum of Art, object 45434 (JP1847),
  <https://www.metmuseum.org/art/collection/search/45434>.
- **File:** <https://images.metmuseum.org/CRDImages/as/original/DP130155.jpg>, fetched 2026-12-06, 3859 × 2594,
  2,342,637 bytes, SHA-256 `cbb9988f2f18b9180a1cc0cf5dbb0e3bbf8f2e85d17930cf6ca9ab36fac36303`.
- **Licence:** Public Domain, as the Met's collection page and its collection API (`isPublicDomain: true`) state it,
  under the Met's Open Access programme.
- **Processing:** resized to 1200 × 806 and saved as JPEG at quality 60 with macOS `sips`
  (`sips -s format jpeg -s formatOptions 60 --resampleWidth 1200`); not cropped. The result is 244,997 bytes,
  SHA-256 `9789947aaeda8220f8d9f3242fac45e313a96dfddea18a602bb9044fda4ce4a5`.

## great-wave.*.trace.json

- **Work:** the same print as `great-wave.jpg`, above.
- **Source:** The Metropolitan Museum of Art, object 45434 (JP1847),
  <https://www.metmuseum.org/art/collection/search/45434>.
- **File:** traced from the museum's original, <https://images.metmuseum.org/CRDImages/as/original/DP130155.jpg>
  (3859 × 2594, SHA-256 `cbb9988f2f18b9180a1cc0cf5dbb0e3bbf8f2e85d17930cf6ca9ab36fac36303`), fetched 2026-12-06.
  The original isn't kept here.
- **Licence:** Public Domain, as for `great-wave.jpg`.
- **Traced:** 2026-12-06 by `scripts/trace_art.py great-wave`, with the settings its `great-wave` entry holds and
  ImageMagick 7.1.2-36, at four levels of detail:
  - `great-wave.rough.trace.json`: 73,111 bytes, SHA-256 `a3adfcde3b73f5a4f86924efed0b9227c1f6ac579e5e3dea0a099ae0283a9d47`
  - `great-wave.low.trace.json`: 155,782 bytes, SHA-256 `c608226372fd3ba3d4721d72536221321151e081f08945bdd0098f6caa199774`
  - `great-wave.medium.trace.json`: 224,284 bytes, SHA-256 `1730f97dd34b728d192fa4c925f44089c386c91267b48960a51d39026709e737`
  - `great-wave.high.trace.json`: 298,989 bytes, SHA-256 `69f5c10c1c656454b25a0b5a5b81ab92a79fc8361d866ccf6448426093ec2ca0`

  Eleven layers, bottom up: `paper`, `sky`, `pale`, `haze`, `wood`, `dusk`, `dark`, `mid`, `deep` (the colour
  blocks, each also covering the darker ones), `line` (the key block) and `spray` (the flecks over the dark
  water). `rough` and `low` are on the 800 × 538 frame the print is drawn in; `medium` and `high` are on a grid twice as fine.
  `scripts/trace_art.py great-wave --check` traces them again and compares; another ImageMagick version may map
  a few pixels differently.

## mona-lisa.*.trace.json

- **Work:** Leonardo da Vinci, *Mona Lisa* (*La Gioconda*), c. 1503–19, oil on poplar panel, Musée du Louvre.
- **Source:** Wikimedia Commons, *Mona Lisa, by Leonardo da Vinci, from C2RMF retouched.jpg*,
  <https://commons.wikimedia.org/wiki/File:Mona_Lisa,_by_Leonardo_da_Vinci,_from_C2RMF_retouched.jpg>: a
  reproduction by the C2RMF (Centre de recherche et de restauration des musées de France), cropped and
  relevelled by a Commons contributor.
- **File:** traced from Commons' 1,920 px rendering of that file (the original is 7,479 × 11,146 and 90 MB),
  <https://upload.wikimedia.org/wikipedia/commons/thumb/e/ec/Mona_Lisa%2C_by_Leonardo_da_Vinci%2C_from_C2RMF_retouched.jpg/1920px-Mona_Lisa%2C_by_Leonardo_da_Vinci%2C_from_C2RMF_retouched.jpg>,
  fetched 2026-12-06, 1920 × 2861, 2,379,957 bytes, SHA-256
  `276868845c54914913c965b208eec75db55c1675489e563852f155c5db58b536`. It isn't kept here. Commons makes its
  renderings on request, so a later fetch may differ by a few bytes and need this hash and the script's updated.
- **Licence:** Public Domain. The Commons page (read 2026-12-06) calls the file "a faithful photographic
  reproduction of a two-dimensional, public domain work of art", marks it with the Public Domain Mark 1.0, and
  notes that the contributor who retouched it released that work into the public domain. It adds that re-use
  of such reproductions may be restricted in some jurisdictions.
- **Traced:** 2026-12-06 by `scripts/trace_art.py mona-lisa`, with the settings its `mona-lisa` entry holds and
  ImageMagick 7.1.2-36, at four levels of detail:
  - `mona-lisa.rough.trace.json`: 122,915 bytes, SHA-256 `d76b8ba74c1c23ed6c8409ce982b7597101105c5ff5e8e7b70229be4ef32218d`
  - `mona-lisa.low.trace.json`: 155,575 bytes, SHA-256 `3003162ee9f9068b0538e31529e9601156590f545a1e99a8f93a734056711d10`
  - `mona-lisa.medium.trace.json`: 184,512 bytes, SHA-256 `d40023ee6d9a7185e9f1cea9d5d54d2e21aa7c5c5cfa1420b2ce5d7769c89c23`
  - `mona-lisa.high.trace.json`: 251,153 bytes, SHA-256 `0bacd861ed61e77bb5a449f1eec81dded097384e9e059d8c2720e38b29a61bcf`

  Eleven layers, bottom up: ten of the painting's tones from lightest to darkest (`light`, `flesh`, `sage`,
  `ochre`, `moss`, `olive`, `umber`, `earth`, `shadow`, `dark`), each also covering the darker ones, and `line`,
  the marks darker than their surroundings (the eyes, the nose, the mouth, the fingers). A painting has no
  colour blocks, so this is a posterised reading of it and not a copy.

## pop-mona.*.trace.json

- **Work:** a pop-art print after Leonardo's *Mona Lisa*, generated with an AI image tool by the repository's
  maintainer and printed for framing: the sitter in
  aviator glasses with a cigar, over a street collage of paint drips and scrawled lettering. Undated.
- **Source:** a photograph of the print, framed behind glass, taken by the repository's maintainer. 1200 × 1600,
  227,552 bytes, SHA-256 `f853146df19f1cf656dacfea0743bac6f48bf25d7563b9c62125609aa45c3252`. It isn't published
  and isn't kept here.
- **Licence:** The Unlicense: the maintainer, who generated the image, dedicates it to the public domain
  (2026-12-06).
- **Traced:** 2026-12-06 by `scripts/trace_art.py pop-mona --source <the photograph>`, with the settings its
  `pop-mona` entry holds and ImageMagick 7.1.2-36, at four levels of detail:
  - `pop-mona.rough.trace.json`: 79,758 bytes, SHA-256 `64dd7dd271dd7920118fe0076cd0cfb1a4f2b1bd8351690ae0ffc3410457163c`
  - `pop-mona.low.trace.json`: 138,592 bytes, SHA-256 `3d8d4dee895219504479fe75ea45aef4c822aeb4143ca8ed5c16abc6c149b983`
  - `pop-mona.medium.trace.json`: 190,848 bytes, SHA-256 `e68229be7f13bb577063a163a2a3b3536816d61fe063fa26ea2c15934ace775c`
  - `pop-mona.high.trace.json`: 258,815 bytes, SHA-256 `b81855f52fccbe6223a7a149e9d007ef76ceb897e5a1336d2cca959e7c0a0d3f`

  The photograph is pulled square from the picture's four corners, and the glass's haze levelled out, before it
  is traced. Fifteen layers, bottom up: fourteen of the print's inks from lightest to darkest (`paper`, `pale`,
  `yellow`, `sky`, `ochre`, `orange`, `green`, `grey`, `blue`, `red`, `brown`, `slate`, `umber`, `black`), each
  also covering the darker ones, and `line`, the marks darker than their surroundings. A window reflected in the
  glass is traced with the picture: a grey patch over the left lens and the hair beside it.

## takiyasha-left.*.trace.json

- **Work:** Utagawa Kuniyoshi, *Takiyasha the Witch and the Skeleton Spectre* (*Sōma no furudairi*), c. 1844,
  colour woodblock print, a triptych. Each of its three sheets is traced apart: `takiyasha-left` (Princess
  Takiyasha reading her scroll), `takiyasha-centre` (the skull over Mitsukuni and his retainer) and
  `takiyasha-right` (the spectre's ribcage).
- **Source:** RISD Museum, Providence, object 13.2336, *Takiyasha Summons a Skeleton to confront Mitsukuni in the
  Sōma Castle*, bequest of Isaac C. Bates,
  <https://risdmuseum.org/art-design/collection/takiyasha-summons-skeleton-confront-mitsukuni-soma-castle-132336>.
- **File:** traced from the museum's image at full size, <https://iiif.micr.io/mveAK/full/max/0/default.jpg>
  (3912 × 1993, 2,156,862 bytes, SHA-256 `87b0418e4177ffc07b0d721594da71a520bd45fb062537d35c2f06085d45e13b`),
  fetched 2026-12-06. The original isn't kept here. The image server makes the file on request; if it ever
  encodes it differently the hash will differ, and the sheets must be traced again from the new file. The sheets
  are its regions of 1230 × 1845 from (80, 88), (1336, 88) and (2596, 88).
- **Licence:** CC0 1.0, as the museum's page for the object states it (read 2026-12-06): "This object is in the
  Public Domain and available under a CC0 1.0 Universal (CC0 1.0) Public Domain Dedication".
- **Traced:** 2026-12-06 by `scripts/trace_art.py takiyasha-left`, with the settings its `takiyasha-left` entry
  holds and ImageMagick 7.1.2-36, at four levels of detail:
  - `takiyasha-left.rough.trace.json`: 129,027 bytes, SHA-256 `e322ab5b9b20282139a7097333a3fc8092ae8273f420600a64bd0ed56c1875e7`
  - `takiyasha-left.low.trace.json`: 247,519 bytes, SHA-256 `0218ff2decc1663bf05adc2d51db001f7d5f53851855966a76d5cfdbebdffcc4`
  - `takiyasha-left.medium.trace.json`: 333,725 bytes, SHA-256 `52ff8a6adb037a4183149fa96b54b62850330a390d78791de9e1d47ef1c0e654`
  - `takiyasha-left.high.trace.json`: 425,469 bytes, SHA-256 `9f7a1b3da3ade7f1d210e8271ec8112d305f85c45142fc327a3d66c0c1136f92`

  Sixteen inks and `line`, the key block; the right sheet has fourteen. The inks are laid in an order chosen to
  redraw few edges, not from light to dark, and each layer covers every later one. A layer is empty where its
  ink has no patch big enough for that level: `sky` in this sheet's `rough`. These traces are larger than the
  others here: up to 450 KB, against 300 KB. Layers, bottom up: `paper`, `red`, `bone`, `peach`, `straw`, `gold`, `rust`, `shade`, `mist`, `ash`, `grey`, `black`, `dusk`, `blue`, `deep`, `sky`, `line`.

## takiyasha-centre.*.trace.json

- **Work:** the centre sheet of Kuniyoshi's triptych, the skull over Mitsukuni and his retainer; see
  `takiyasha-left.*.trace.json` above.
- **Source:** the same object and the same file as `takiyasha-left.*.trace.json`, above.
- **Licence:** CC0 1.0, as for `takiyasha-left.*.trace.json`.
- **Traced:** 2026-12-06 by `scripts/trace_art.py takiyasha-centre`, with the settings its `takiyasha-centre`
  entry holds and ImageMagick 7.1.2-36, at four levels of detail:
  - `takiyasha-centre.rough.trace.json`: 141,659 bytes, SHA-256 `07b91d9a336039b1cbe0023eb03c2bbec9a5b32d5c7c655d8f724a2802b0bf41`
  - `takiyasha-centre.low.trace.json`: 256,718 bytes, SHA-256 `ff3a5ce3783f7975e45b520278ce12aa625075c7bcc633853d9769fccf55597a`
  - `takiyasha-centre.medium.trace.json`: 318,048 bytes, SHA-256 `29c650efd17cfeabaec9f191ab44dd30234d80670a8080eec848f19a9ed8d569`
  - `takiyasha-centre.high.trace.json`: 371,477 bytes, SHA-256 `c7827b271493a3059e74a6706c6da99ab2153db0d1f088e218272d23e96af542`

  Layers, bottom up: `sky`, `peach`, `straw`, `paper`, `bone`, `mist`, `gold`, `shade`, `ash`, `grey`, `dusk`, `black`, `rust`, `red`, `blue`, `deep`, `line`.

## takiyasha-right.*.trace.json

- **Work:** the right sheet of Kuniyoshi's triptych, the spectre's ribcage; see `takiyasha-left.*.trace.json`
  above.
- **Source:** the same object and the same file as `takiyasha-left.*.trace.json`, above.
- **Licence:** CC0 1.0, as for `takiyasha-left.*.trace.json`.
- **Traced:** 2026-12-06 by `scripts/trace_art.py takiyasha-right`, with the settings its `takiyasha-right` entry
  holds and ImageMagick 7.1.2-36, at four levels of detail:
  - `takiyasha-right.rough.trace.json`: 78,635 bytes, SHA-256 `c15e867f2f3738426bb3f699909eb63b1e3b21d429e2b50fabd60d781e003e48`
  - `takiyasha-right.low.trace.json`: 149,212 bytes, SHA-256 `239defc465fd81b2b61ae308c62d2a99ee9ea33cb0d8c1c3e3c967aa9b2724cb`
  - `takiyasha-right.medium.trace.json`: 186,161 bytes, SHA-256 `47515c5fee0f76dcd00ae875e6d396a825f67141c2a504468d25d256c0cdeaa8`
  - `takiyasha-right.high.trace.json`: 222,270 bytes, SHA-256 `afef7d0798cc267237fef9c9cb625f83c19c1dc2dfc76fbc862adf782e269bd3`

  Layers, bottom up: `sky`, `red`, `rust`, `gold`, `straw`, `peach`, `mist`, `bone`, `paper`, `black`, `dusk`, `shade`, `grey`, `ash`, `line`.
