# Artwork scans and traces

Artworks in the public domain that a strip quotes, by age or by their owner's dedication (see
[ADR 0003](../../../docs/design/0003-dedicated-artworks.md)): a scan, embedded in its SVG as a data URI (see
[ADR 0001](../../../docs/design/0001-embedded-artwork-scans.md)), or a trace of one, its colour blocks as layers of
vector paths (see [ADR 0002](../../../docs/design/0002-traced-artworks.md)). Every file here has an entry below
naming its source and licence; a test fails on a file without one. A trace is JSON, gzipped on disk
(`.trace.json.gz`): the bytes and SHA-256 its entry gives are the unpacked JSON's, which is what a page carries and
doesn't change with the zlib that packed it. How a trace is made, and how to add one, is in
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

## great-wave.*.trace.json.gz

- **Work:** the same print as `great-wave.jpg`, above.
- **Source:** The Metropolitan Museum of Art, object 45434 (JP1847),
  <https://www.metmuseum.org/art/collection/search/45434>.
- **File:** traced from the museum's original, <https://images.metmuseum.org/CRDImages/as/original/DP130155.jpg>
  (3859 × 2594, SHA-256 `cbb9988f2f18b9180a1cc0cf5dbb0e3bbf8f2e85d17930cf6ca9ab36fac36303`), fetched 2026-12-06.
  The original isn't kept here.
- **Licence:** Public Domain, as for `great-wave.jpg`.
- **Traced:** 2026-12-06 by `scripts/trace_art.py great-wave`, with the settings its `great-wave` entry holds and
  ImageMagick 7.1.2-36, at four levels of detail:
  - `great-wave.rough.trace.json.gz`: 73,111 bytes, SHA-256 `a3adfcde3b73f5a4f86924efed0b9227c1f6ac579e5e3dea0a099ae0283a9d47`
  - `great-wave.low.trace.json.gz`: 155,782 bytes, SHA-256 `c608226372fd3ba3d4721d72536221321151e081f08945bdd0098f6caa199774`
  - `great-wave.medium.trace.json.gz`: 224,284 bytes, SHA-256 `1730f97dd34b728d192fa4c925f44089c386c91267b48960a51d39026709e737`
  - `great-wave.high.trace.json.gz`: 298,989 bytes, SHA-256 `69f5c10c1c656454b25a0b5a5b81ab92a79fc8361d866ccf6448426093ec2ca0`

  Eleven layers, bottom up: `paper`, `sky`, `pale`, `haze`, `wood`, `dusk`, `dark`, `mid`, `deep` (the colour
  blocks, each also covering the darker ones), `line` (the key block) and `spray` (the flecks over the dark
  water). `rough` and `low` are on the 800 × 538 frame the print is drawn in; `medium` and `high` are on a grid twice as fine.
  `scripts/trace_art.py great-wave --check` traces them again and compares; another ImageMagick version may map
  a few pixels differently.

## mona-lisa.*.trace.json.gz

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
  - `mona-lisa.rough.trace.json.gz`: 122,915 bytes, SHA-256 `d76b8ba74c1c23ed6c8409ce982b7597101105c5ff5e8e7b70229be4ef32218d`
  - `mona-lisa.low.trace.json.gz`: 155,575 bytes, SHA-256 `3003162ee9f9068b0538e31529e9601156590f545a1e99a8f93a734056711d10`
  - `mona-lisa.medium.trace.json.gz`: 184,512 bytes, SHA-256 `d40023ee6d9a7185e9f1cea9d5d54d2e21aa7c5c5cfa1420b2ce5d7769c89c23`
  - `mona-lisa.high.trace.json.gz`: 251,153 bytes, SHA-256 `0bacd861ed61e77bb5a449f1eec81dded097384e9e059d8c2720e38b29a61bcf`

  Eleven layers, bottom up: ten of the painting's tones from lightest to darkest (`light`, `flesh`, `sage`,
  `ochre`, `moss`, `olive`, `umber`, `earth`, `shadow`, `dark`), each also covering the darker ones, and `line`,
  the marks darker than their surroundings (the eyes, the nose, the mouth, the fingers). A painting has no
  colour blocks, so this is a posterised reading of it and not a copy.

## pop-mona.*.trace.json.gz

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
  - `pop-mona.rough.trace.json.gz`: 79,758 bytes, SHA-256 `64dd7dd271dd7920118fe0076cd0cfb1a4f2b1bd8351690ae0ffc3410457163c`
  - `pop-mona.low.trace.json.gz`: 138,592 bytes, SHA-256 `3d8d4dee895219504479fe75ea45aef4c822aeb4143ca8ed5c16abc6c149b983`
  - `pop-mona.medium.trace.json.gz`: 190,848 bytes, SHA-256 `e68229be7f13bb577063a163a2a3b3536816d61fe063fa26ea2c15934ace775c`
  - `pop-mona.high.trace.json.gz`: 258,815 bytes, SHA-256 `b81855f52fccbe6223a7a149e9d007ef76ceb897e5a1336d2cca959e7c0a0d3f`

  The photograph is pulled square from the picture's four corners, and the glass's haze levelled out, before it
  is traced. Fifteen layers, bottom up: fourteen of the print's inks from lightest to darkest (`paper`, `pale`,
  `yellow`, `sky`, `ochre`, `orange`, `green`, `grey`, `blue`, `red`, `brown`, `slate`, `umber`, `black`), each
  also covering the darker ones, and `line`, the marks darker than their surroundings. A window reflected in the
  glass is traced with the picture: a grey patch over the left lens and the hair beside it.

## takiyasha-left.*.trace.json.gz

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
  - `takiyasha-left.rough.trace.json.gz`: 129,027 bytes, SHA-256 `e322ab5b9b20282139a7097333a3fc8092ae8273f420600a64bd0ed56c1875e7`
  - `takiyasha-left.low.trace.json.gz`: 247,519 bytes, SHA-256 `0218ff2decc1663bf05adc2d51db001f7d5f53851855966a76d5cfdbebdffcc4`
  - `takiyasha-left.medium.trace.json.gz`: 333,725 bytes, SHA-256 `52ff8a6adb037a4183149fa96b54b62850330a390d78791de9e1d47ef1c0e654`
  - `takiyasha-left.high.trace.json.gz`: 425,469 bytes, SHA-256 `9f7a1b3da3ade7f1d210e8271ec8112d305f85c45142fc327a3d66c0c1136f92`

  Sixteen inks and `line`, the key block; the right sheet has fourteen. The inks are laid in an order chosen to
  redraw few edges, not from light to dark, and each layer covers every later one. A layer is empty where its
  ink has no patch big enough for that level: `sky` in this sheet's `rough`. These traces are larger than the
  others here: up to 450 KB, against 300 KB. Layers, bottom up: `paper`, `red`, `bone`, `peach`, `straw`, `gold`, `rust`, `shade`, `mist`, `ash`, `grey`, `black`, `dusk`, `blue`, `deep`, `sky`, `line`.

## takiyasha-centre.*.trace.json.gz

- **Work:** the centre sheet of Kuniyoshi's triptych, the skull over Mitsukuni and his retainer; see
  `takiyasha-left.*.trace.json.gz` above.
- **Source:** the same object and the same file as `takiyasha-left.*.trace.json.gz`, above.
- **Licence:** CC0 1.0, as for `takiyasha-left.*.trace.json.gz`.
- **Traced:** 2026-12-06 by `scripts/trace_art.py takiyasha-centre`, with the settings its `takiyasha-centre`
  entry holds and ImageMagick 7.1.2-36, at four levels of detail:
  - `takiyasha-centre.rough.trace.json.gz`: 141,659 bytes, SHA-256 `07b91d9a336039b1cbe0023eb03c2bbec9a5b32d5c7c655d8f724a2802b0bf41`
  - `takiyasha-centre.low.trace.json.gz`: 256,718 bytes, SHA-256 `ff3a5ce3783f7975e45b520278ce12aa625075c7bcc633853d9769fccf55597a`
  - `takiyasha-centre.medium.trace.json.gz`: 318,048 bytes, SHA-256 `29c650efd17cfeabaec9f191ab44dd30234d80670a8080eec848f19a9ed8d569`
  - `takiyasha-centre.high.trace.json.gz`: 371,477 bytes, SHA-256 `c7827b271493a3059e74a6706c6da99ab2153db0d1f088e218272d23e96af542`

  Layers, bottom up: `sky`, `peach`, `straw`, `paper`, `bone`, `mist`, `gold`, `shade`, `ash`, `grey`, `dusk`, `black`, `rust`, `red`, `blue`, `deep`, `line`.

## takiyasha-right.*.trace.json.gz

- **Work:** the right sheet of Kuniyoshi's triptych, the spectre's ribcage; see `takiyasha-left.*.trace.json.gz`
  above.
- **Source:** the same object and the same file as `takiyasha-left.*.trace.json.gz`, above.
- **Licence:** CC0 1.0, as for `takiyasha-left.*.trace.json.gz`.
- **Traced:** 2026-12-06 by `scripts/trace_art.py takiyasha-right`, with the settings its `takiyasha-right` entry
  holds and ImageMagick 7.1.2-36, at four levels of detail:
  - `takiyasha-right.rough.trace.json.gz`: 78,635 bytes, SHA-256 `c15e867f2f3738426bb3f699909eb63b1e3b21d429e2b50fabd60d781e003e48`
  - `takiyasha-right.low.trace.json.gz`: 149,212 bytes, SHA-256 `239defc465fd81b2b61ae308c62d2a99ee9ea33cb0d8c1c3e3c967aa9b2724cb`
  - `takiyasha-right.medium.trace.json.gz`: 186,161 bytes, SHA-256 `47515c5fee0f76dcd00ae875e6d396a825f67141c2a504468d25d256c0cdeaa8`
  - `takiyasha-right.high.trace.json.gz`: 222,270 bytes, SHA-256 `afef7d0798cc267237fef9c9cb625f83c19c1dc2dfc76fbc862adf782e269bd3`

  Layers, bottom up: `sky`, `red`, `rust`, `gold`, `straw`, `peach`, `mist`, `bone`, `paper`, `black`, `dusk`, `shade`, `grey`, `ash`, `line`.

## red-fuji.*.trace.json.gz

- **Work:** Katsushika Hokusai, *South Wind, Clear Sky (Gaifū kaisei)*, also known as *Red Fuji*, from the series
  *Thirty-six Views of Mount Fuji*, c. 1830–32, woodblock print.
- **Source:** The Metropolitan Museum of Art, object 36490 (JP9),
  <https://www.metmuseum.org/art/collection/search/36490>.
- **File:** traced from the museum's original, <https://images.metmuseum.org/CRDImages/as/original/DP141062.jpg>
  (3865 × 2665, 3,158,200 bytes, SHA-256 `93bfb76167159d101f3cba62c3dda63e0668faca3e91f5f62afcb74e735afbb3`), fetched 2026-12-06.
  The original isn't kept here.
- **Licence:** Public Domain, as the Met's collection page (read 2026-12-06) and its collection API
  (`isPublicDomain: true`) state it, under the Met's Open Access programme.
- **Traced:** 2026-12-07 by `scripts/trace_art.py red-fuji`, with the settings its `red-fuji` entry holds and
  ImageMagick 7.1.2-36, at four levels of detail:
  - `red-fuji.rough.trace.json.gz`: 68,976 bytes, SHA-256 `e30a55dc7c837157baa7b1dd7fc2973732a6de69a3cf8fdd25ecdbe04337ff06`
  - `red-fuji.low.trace.json.gz`: 135,813 bytes, SHA-256 `f71d67d134e625f9ac4519a0ea4e855a8f61ee7a0e2d073a4a368449274d0e0a`
  - `red-fuji.medium.trace.json.gz`: 219,876 bytes, SHA-256 `7303d26c7468cb242734589251d4e54974201fd7811a0ea99edebe0462d28416`
  - `red-fuji.high.trace.json.gz`: 281,084 bytes, SHA-256 `6381d2866eeb32ad7dda2407828373fc64e629830fe962827c81b4ed2da008be`

  Eleven layers, bottom up: the paper, nine inks from lightest to darkest (`pale`, `haze`, `rose`, `red`, `teal`,
  `blue`, `peak`, `forest`, `deep`), each also covering the darker ones, and `line`, the key block. The sheet's
  margins are cropped away. The sky and the slope are printed graded and come out as bands.

## young-woman.*.trace.json.gz

- **Work:** Johannes Vermeer, *Study of a Young Woman*, c. 1665–67, oil on canvas.
- **Source:** The Metropolitan Museum of Art, object 437879,
  <https://www.metmuseum.org/art/collection/search/437879>.
- **File:** traced from the museum's original, <https://images.metmuseum.org/CRDImages/ep/original/DP353256.jpg>
  (3454 × 3866, 3,111,487 bytes, SHA-256 `e36184c22ef6b2719c76185328722899c03d8fba95171962da7d6625898d2fd4`), fetched 2026-12-06.
  The original isn't kept here.
- **Licence:** Public Domain, as the Met's collection page (read 2026-12-06) and its collection API
  (`isPublicDomain: true`) state it, under the Met's Open Access programme.
- **Traced:** 2026-12-07 by `scripts/trace_art.py young-woman`, with the settings its `young-woman` entry holds and
  ImageMagick 7.1.2-36, at four levels of detail:
  - `young-woman.rough.trace.json.gz`: 33,923 bytes, SHA-256 `d991d619a3a714897f78dc34977e65647002354de4d3920dc9449f64c33dfd0b`
  - `young-woman.low.trace.json.gz`: 44,726 bytes, SHA-256 `46f66371558e69ecf4b51f4f59bbe3dc21942341a4d17b2ce3636ae9365c135b`
  - `young-woman.medium.trace.json.gz`: 54,750 bytes, SHA-256 `6959c1dd7290153411b4e1b115d17d15e0866db74efd70c16b023f6a7bc114b9`
  - `young-woman.high.trace.json.gz`: 78,549 bytes, SHA-256 `c47adcf26917bc45c719754908945711bdc6d2c790e0b92ef1476189064b1956`

  Twelve layers, bottom up: eleven of the painting's tones from lightest to darkest (`light`, `silk`, `flesh`,
  `clay`, `fold`, `tan`, `grey`, `brown`, `slate`, `umber`, `dark`), each also covering the darker ones, and
  `line`, the marks darker than their surroundings. A posterised reading of the painting, not a copy; the
  photograph's edge, where the canvas ends, is cropped away.

## wheat-field.*.trace.json.gz

- **Work:** Vincent van Gogh, *Wheat Field with Cypresses*, 1889, oil on canvas.
- **Source:** The Metropolitan Museum of Art, object 436535,
  <https://www.metmuseum.org/art/collection/search/436535>.
- **File:** traced from the museum's original, <https://images.metmuseum.org/CRDImages/ep/original/DP-42549-001.jpg>
  (4000 × 3184, 8,291,194 bytes, SHA-256 `b46d02a42fd3bb13b022cefc5beaa997b1d7a28cd7b53e4413d940aa0dc4014d`), fetched 2026-12-06.
  The original isn't kept here.
- **Licence:** Public Domain, as the Met's collection page (read 2026-12-06) and its collection API
  (`isPublicDomain: true`) state it, under the Met's Open Access programme.
- **Traced:** 2026-12-07 by `scripts/trace_art.py wheat-field`, with the settings its `wheat-field` entry holds and
  ImageMagick 7.1.2-36, at four levels of detail:
  - `wheat-field.rough.trace.json.gz`: 115,090 bytes, SHA-256 `acec9fb5a6fe0df4fc0a55e803dacc9cb5d6bb2b60e1eafd1fb1969bf7dfa6ad`
  - `wheat-field.low.trace.json.gz`: 166,984 bytes, SHA-256 `c0da64c9a19f386c6aef5d107cb67d2f0ffcf202bbe1b6df1c8c87b3e916df05`
  - `wheat-field.medium.trace.json.gz`: 216,244 bytes, SHA-256 `478ed0a35a17e2bd6cadc493b77ee3e15caa0d619bede24000b4f50fc3827900`
  - `wheat-field.high.trace.json.gz`: 283,887 bytes, SHA-256 `ab57f180dfd32bba5742cbeb2f6d185a72dc8ea650f51b7ed6f4fc89c106a76d`

  Fourteen layers, bottom up: fourteen of the painting's colours from lightest to darkest (`cream`, `cloud`,
  `mint`, `sky`, `haze`, `straw`, `blue`, `teal`, `gold`, `leaf`, `ochre`, `deep`, `cypress`, `dark`), each also
  covering the darker ones; no line. The photograph's levels and saturation are raised before its colours are
  mapped, so the inks are brighter than the photograph. A posterised reading of the painting, not a copy; the
  canvas's edges are cropped away.

## grande-jatte-study.*.trace.json.gz

- **Work:** Georges Seurat, *Study for "A Sunday on La Grande Jatte"*, 1884, oil on canvas.
- **Source:** The Metropolitan Museum of Art, object 437658,
  <https://www.metmuseum.org/art/collection/search/437658>.
- **File:** traced from the museum's original, <https://images.metmuseum.org/CRDImages/ep/original/DP259921.jpg>
  (1959 × 1332, 2,472,624 bytes, SHA-256 `8a29dffca27e38032e364ca47542759da3e5943be9836311e07e9a5a708c55b0`), fetched 2026-12-06.
  The original isn't kept here.
- **Licence:** Public Domain, as the Met's collection page (read 2026-12-06) and its collection API
  (`isPublicDomain: true`) state it, under the Met's Open Access programme.
- **Traced:** 2026-12-07 by `scripts/trace_art.py grande-jatte-study`, with the settings its `grande-jatte-study` entry holds and
  ImageMagick 7.1.2-36, at four levels of detail:
  - `grande-jatte-study.rough.trace.json.gz`: 129,831 bytes, SHA-256 `fdcb1cdc79947cfc8b052eddefa7ae94e482e0d0e79bfcf15ddb376a81b2e3b6`
  - `grande-jatte-study.low.trace.json.gz`: 181,936 bytes, SHA-256 `83d492c412b9809f2393785a839c21c96c670f891c9ea70a7e799d1885f280c9`
  - `grande-jatte-study.medium.trace.json.gz`: 238,292 bytes, SHA-256 `3450c895d92d92be6c6a21d777ef584a49967862373551d5eedd309f062de393`
  - `grande-jatte-study.high.trace.json.gz`: 282,114 bytes, SHA-256 `2a9e0f71f75c595ba8d57f108c16afc526995bab2f64155d0054b0d50be22434`

  Fifteen layers, bottom up: fifteen colours from lightest to darkest (`cream`, `grey`, `sand`, `lime`, `grass`,
  `leaf`, `moss`, `water`, `rose`, `green`, `red`, `olive`, `mauve`, `pine`, `dark`), each also covering the
  darker ones; no line. The painting's dots are not traced: each ink is what the dots of an area mix to, after
  the photograph's levels and saturation are raised. Seurat's painted border is cropped away.

## rhinoceros.*.trace.json.gz

- **Work:** Albrecht Dürer, *The Rhinoceros*, 1515, woodcut.
- **Source:** The Metropolitan Museum of Art, object 356497,
  <https://www.metmuseum.org/art/collection/search/356497>.
- **File:** traced from the museum's original, <https://images.metmuseum.org/CRDImages/dp/original/DT241450.jpg>
  (3811 × 3049, 3,384,443 bytes, SHA-256 `0ef189016f40f7edd267b263ca1984d1deeb5e586ff3d9d45cc91f82e7f62988`), fetched 2026-12-06.
  The original isn't kept here.
- **Licence:** Public Domain, as the Met's collection page (read 2026-12-06) and its collection API
  (`isPublicDomain: true`) state it, under the Met's Open Access programme.
- **Traced:** 2026-12-07 by `scripts/trace_art.py rhinoceros`, with the settings its `rhinoceros` entry holds and
  ImageMagick 7.1.2-36, at four levels of detail:
  - `rhinoceros.rough.trace.json.gz`: 102,869 bytes, SHA-256 `2ebda5786747e486b7b9230b010487ef05fa6fa3543ed3cd8db963b0051e1b52`
  - `rhinoceros.low.trace.json.gz`: 171,177 bytes, SHA-256 `f89e4f1b8d3986d2f3bf70732283cc4a410a9faa09d3e12c8d8cc5b389ca8ea7`
  - `rhinoceros.medium.trace.json.gz`: 231,467 bytes, SHA-256 `0c15aa382a2af418cbef5ff1733af2a26539daed32b05ab46a4c2c5c1b4d0167`
  - `rhinoceros.high.trace.json.gz`: 291,669 bytes, SHA-256 `12c77f984cfdf0501f5dae736c7883ed29de7272fc75990d2399009ab318e983`

  Three layers, bottom up: `paper`, `tone` (a grey where the hatching is too close to draw line by line) and
  `ink` (the line). The five lines of letterpress above the animal are cropped away; the date, the title and
  Dürer's monogram stay.

## madame-x.*.trace.json.gz

- **Work:** John Singer Sargent, *Madame X (Virginie Amélie Avegno Gautreau)*, 1883–84, oil on canvas.
- **Source:** The Metropolitan Museum of Art, object 12127,
  <https://www.metmuseum.org/art/collection/search/12127>.
- **File:** traced from the museum's original, <https://images.metmuseum.org/CRDImages/ad/original/DP-29006-001.jpg>
  (2336 × 4000, 1,574,173 bytes, SHA-256 `ecab5a2ec286266f190149823b54cbbfb591f8fad7066c1ab86ef21f94fb9aeb`), fetched 2026-12-06.
  The original isn't kept here.
- **Licence:** Public Domain, as the Met's collection page (read 2026-12-06) and its collection API
  (`isPublicDomain: true`) state it, under the Met's Open Access programme.
- **Traced:** 2026-12-07 by `scripts/trace_art.py madame-x`, with the settings its `madame-x` entry holds and
  ImageMagick 7.1.2-36, at four levels of detail:
  - `madame-x.rough.trace.json.gz`: 39,125 bytes, SHA-256 `80cae689c22b7325a010383d73ee10405fa225ba8d05c6eb49b75b5b97cee14d`
  - `madame-x.low.trace.json.gz`: 59,017 bytes, SHA-256 `23fb81db01086b210600fdc71e3e35959a8f82dbb293f9bb40196062c95a1f7c`
  - `madame-x.medium.trace.json.gz`: 75,343 bytes, SHA-256 `a406900d716bd3be0935bd6e1b3a623ababca3313338a06007890f4cd6545593`
  - `madame-x.high.trace.json.gz`: 104,887 bytes, SHA-256 `deb0184164d6ebdaa31f45c4aeac2b307bcf3aa18a95be0d743b71be03858c35`

  Eleven layers, bottom up: ten of the painting's tones from lightest to darkest (`light`, `flesh`, `shade`,
  `taupe`, `table`, `wall`, `rust`, `umber`, `sheen`, `black`), each also covering the darker ones, and `line`,
  the marks darker than their surroundings. A posterised reading of the painting, not a copy; the photograph's
  black surround is cropped away.

## sudden-shower.*.trace.json.gz

- **Work:** Utagawa Hiroshige, *Sudden Shower over Shin-Ōhashi Bridge and Atake (Ōhashi Atake no yūdachi)*, from the
  series *One Hundred Famous Views of Edo*, 1857, woodblock print.
- **Source:** The Metropolitan Museum of Art, object 36461 (JP643),
  <https://www.metmuseum.org/art/collection/search/36461>.
- **File:** traced from the museum's original, <https://images.metmuseum.org/CRDImages/as/original/DP121525.jpg>
  (1335 × 1908, 2,401,764 bytes, SHA-256 `94f50331d96a44b6fa522fe40928c61f5a423d60a309f19dcac1c637d1065fde`), fetched 2026-12-07.
  The original isn't kept here.
- **Licence:** Public Domain, as the Met's collection page (read 2026-12-07) and its collection API
  (`isPublicDomain: true`) state it, under the Met's Open Access programme.
- **Traced:** 2026-12-07 by `scripts/trace_art.py sudden-shower`, with the settings its `sudden-shower` entry holds and
  ImageMagick 7.1.2-36, at four levels of detail:
  - `sudden-shower.rough.trace.json.gz`: 84,589 bytes, SHA-256 `3bfdae68ed777153c283d53fa13fdc054531a01894a8627ffa4c4457ad9d74a9`
  - `sudden-shower.low.trace.json.gz`: 161,599 bytes, SHA-256 `c152e57eeb743a6e602158a466a8aaf4b16f7b0dba31dbd70ac5032c40d4951f`
  - `sudden-shower.medium.trace.json.gz`: 203,469 bytes, SHA-256 `73c226f99fe87c16775eaefb1508331b008319460d67b47af2d9fc5ed2f4c3bc`
  - `sudden-shower.high.trace.json.gz`: 256,634 bytes, SHA-256 `167b481b7849f8bcd2d4ada6c118e5c8114796b98ff2fcba396927a8e62086a0`

  Eleven layers, bottom up: the paper, nine inks from lightest to darkest (`tan`, `water`, `wood`, `brown`, `red`,
  `slate`, `grey`, `deep`, `black`), each also covering the darker ones, and `line`, the key block, which
  carries the rain. The sheet's margins are cropped away.

## harvesters.*.trace.json.gz

- **Work:** Pieter Bruegel the Elder, *The Harvesters*, 1565, oil on oak.
- **Source:** The Metropolitan Museum of Art, object 435809,
  <https://www.metmuseum.org/art/collection/search/435809>.
- **File:** traced from the museum's original, <https://images.metmuseum.org/CRDImages/ep/original/DP119115.jpg>
  (3811 × 2809, 3,030,733 bytes, SHA-256 `3d2a611f7787bee1a38ba1e9976535ea5497c2e4a26cd52ae2142c5f74dc6a49`), fetched 2026-12-07.
  The original isn't kept here.
- **Licence:** Public Domain, as the Met's collection page (read 2026-12-07) and its collection API
  (`isPublicDomain: true`) state it, under the Met's Open Access programme.
- **Traced:** 2026-12-07 by `scripts/trace_art.py harvesters`, with the settings its `harvesters` entry holds and
  ImageMagick 7.1.2-36, at four levels of detail:
  - `harvesters.rough.trace.json.gz`: 160,988 bytes, SHA-256 `651baa5c07960f6a5ec89f8be3035c926e2c006c65b1aa82ebadb841d33fc9e9`
  - `harvesters.low.trace.json.gz`: 236,112 bytes, SHA-256 `2084f4a01f46b69dac742d8f6d516b94301f30f2cea1a915dd17a1cc1f2896d3`
  - `harvesters.medium.trace.json.gz`: 278,192 bytes, SHA-256 `d370eb8726f17276617a4ddb52ac7bf10273509845069906ecedebed554122b8`
  - `harvesters.high.trace.json.gz`: 296,553 bytes, SHA-256 `a3214425ebd7402c96c748f8f9dc67c1ad01043cac5f0a3805236d413b994a04`

  Fourteen layers, bottom up: thirteen of the painting's tones from lightest to darkest (`sky`, `haze`, `grey`,
  `wheat`, `gold`, `straw`, `tan`, `sage`, `ochre`, `olive`, `brown`, `umber`, `dark`), each also covering the
  darker ones, and `line`, the marks darker than their surroundings. The photograph's levels and saturation are
  raised a little before its colours are mapped. A posterised reading of the painting, not a copy.

## mada-primavesi.*.trace.json.gz

- **Work:** Gustav Klimt, *Mäda Primavesi (1903–2000)*, 1912–13, oil on canvas.
- **Source:** The Metropolitan Museum of Art, object 436819,
  <https://www.metmuseum.org/art/collection/search/436819>.
- **File:** traced from the museum's original, <https://images.metmuseum.org/CRDImages/ep/original/DP243354.jpg>
  (2876 × 3877, 3,740,645 bytes, SHA-256 `708f5e75a0d13796630a208308d61dcbbefeb0222917dada970f1c3d1e28ba42`), fetched 2026-12-07.
  The original isn't kept here.
- **Licence:** Public Domain, as the Met's collection page (read 2026-12-07) and its collection API
  (`isPublicDomain: true`) state it, under the Met's Open Access programme.
- **Traced:** 2026-12-07 by `scripts/trace_art.py mada-primavesi`, with the settings its `mada-primavesi` entry holds and
  ImageMagick 7.1.2-36, at four levels of detail:
  - `mada-primavesi.rough.trace.json.gz`: 109,244 bytes, SHA-256 `56ee9e93462f6a216a7f071071c2df15cd03350dd9ebb1985b36dc571c0bac36`
  - `mada-primavesi.low.trace.json.gz`: 187,646 bytes, SHA-256 `1c14e5b9212b694309aa638edcbdad316e5033e9f0f5e630c2c81685f6cb8d33`
  - `mada-primavesi.medium.trace.json.gz`: 238,930 bytes, SHA-256 `35970d8faf912777a486a31f3d287d0ed077163df64152759aaa706bef254d72`
  - `mada-primavesi.high.trace.json.gz`: 291,704 bytes, SHA-256 `968ab7f92dd83d313610b9df4c02ea101feeec5fb76c2ba23fc17c9e49bb8f11`

  Fifteen layers, bottom up: fourteen colours from lightest to darkest (`white`, `pale`, `cream`, `skin`, `mint`,
  `blush`, `pink`, `lilac`, `green`, `violet`, `rose`, `brown`, `blue`, `hair`), each also covering the darker
  ones, and `line`, which is empty at `rough`. The photograph's levels and saturation are raised before its
  colours are mapped. A posterised reading of the painting, not a copy.

## dance-class.*.trace.json.gz

- **Work:** Edgar Degas, *The Dance Class*, 1874, oil on canvas.
- **Source:** The Metropolitan Museum of Art, object 438817,
  <https://www.metmuseum.org/art/collection/search/438817>.
- **File:** traced from the museum's original, <https://images.metmuseum.org/CRDImages/ep/original/DP-20101-001.jpg>
  (3710 × 4000, 5,207,233 bytes, SHA-256 `10059dd5a1da4ea6bf30e778c0d1a334e1ea104018415a93e4c79525a73bdeaf`), fetched 2026-12-07.
  The original isn't kept here.
- **Licence:** Public Domain, as the Met's collection page (read 2026-12-07) and its collection API
  (`isPublicDomain: true`) state it, under the Met's Open Access programme.
- **Traced:** 2026-12-07 by `scripts/trace_art.py dance-class`, with the settings its `dance-class` entry holds and
  ImageMagick 7.1.2-36, at four levels of detail:
  - `dance-class.rough.trace.json.gz`: 133,382 bytes, SHA-256 `be1b20e0048dbc30c63b627dcf186293aaa64a560178dae560deebe99165ef7b`
  - `dance-class.low.trace.json.gz`: 194,957 bytes, SHA-256 `e4cfc5f0e2b26ae9e04005262c9b21e4c7af5c22099afd98e22e13e77d9c5db9`
  - `dance-class.medium.trace.json.gz`: 238,962 bytes, SHA-256 `3494452920b84194bd3703475fd2f706f34b99ebe32fa9c25a88459721a0eb84`
  - `dance-class.high.trace.json.gz`: 284,943 bytes, SHA-256 `1f2ac3974d6588632f24036d8e9b89c50fc2e4d8be36e22697c402997f710362`

  Thirteen layers, bottom up: twelve of the painting's tones from lightest to darkest (`white`, `tulle`, `skin`,
  `floor`, `wall`, `tan`, `wood`, `sage`, `red`, `brown`, `umber`, `dark`), each also covering the darker ones,
  and `line`. The photograph's levels and saturation are raised before its colours are mapped. A posterised
  reading of the painting, not a copy; the canvas's edges are cropped away.
