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
  - `great-wave.rough.trace.json.gz`: 63,322 bytes, SHA-256 `e156629670324afffca140525bfda4c29a19132a9302bf10318a3fc10850288c`
  - `great-wave.low.trace.json.gz`: 127,994 bytes, SHA-256 `8062ff037e515721f26551b0b22f75266de4d439ba1aeb614890d00a5ca783f9`
  - `great-wave.medium.trace.json.gz`: 201,781 bytes, SHA-256 `3ab525c4bb2eaf316d629fe13b33757be3636050d5ef515e2e2bf1f1c2d09370`
  - `great-wave.high.trace.json.gz`: 269,449 bytes, SHA-256 `5d17ea0b09f9f80eb3d3408d5aa2c6d00d42c676c4f349b2716760676a907e18`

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
  - `mona-lisa.rough.trace.json.gz`: 89,837 bytes, SHA-256 `6d3938a112e35d6c2d9c6a559a01bc8c479ea5d24e6f8c6abd9928af35cb5b5f`
  - `mona-lisa.low.trace.json.gz`: 114,152 bytes, SHA-256 `0dd539b353c8393e2928a2c47fcf70d0f6f7fe0c0f3fa6d25934602e1e333870`
  - `mona-lisa.medium.trace.json.gz`: 159,381 bytes, SHA-256 `3c16645636fb54da49d9368a430fc6722280be02bbe13e8ba9d23cd9ff0d6e2c`
  - `mona-lisa.high.trace.json.gz`: 217,852 bytes, SHA-256 `15d011e2609f456928d488f1fb4cf2f85d09170d8e4826c9a26693fb4afaeba4`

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
  - `pop-mona.rough.trace.json.gz`: 69,297 bytes, SHA-256 `f8a79487a77ec5f1f1a23864374250ddff001f2d6c27f477163a8631290c0e57`
  - `pop-mona.low.trace.json.gz`: 120,590 bytes, SHA-256 `9bf448e0c8933194a805a5bec17c69444c282ae1372d8fd7596287e3dac9dace`
  - `pop-mona.medium.trace.json.gz`: 175,191 bytes, SHA-256 `0ab874b4648983a0a7fb66abcd32a4a11df313615a5b748652c709d6e6d96de4`
  - `pop-mona.high.trace.json.gz`: 237,746 bytes, SHA-256 `46a5a82ca3a9f1bb30a429f4c8928b9ad1c969a09fa06f2700810768084fa69d`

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
- **Traced:** 2026-12-07 by `scripts/trace_art.py takiyasha-left`, with the settings its `takiyasha-left` entry
  holds and ImageMagick 7.1.2-36, at four levels of detail:
  - `takiyasha-left.rough.trace.json.gz`: 88,588 bytes, SHA-256 `e39586b7ff12836d7c35436e954c4b06f13aa582f2f1c431efe90636b1b4ec64`
  - `takiyasha-left.low.trace.json.gz`: 168,922 bytes, SHA-256 `78e0964b5db394ae90de2c8501839fdaebe7c5be4eb9caf6d307b0fe20a8f425`
  - `takiyasha-left.medium.trace.json.gz`: 256,040 bytes, SHA-256 `85f7d493872c642e7f7f959087e36f3d6db47bc5f4677ad526d9bd9b44744da9`
  - `takiyasha-left.high.trace.json.gz`: 327,189 bytes, SHA-256 `6fb66f1cd25dae3b235e4c68cf186a1d117f49f6c94190438fc0a38a266ba337`

  Sixteen inks and `line`, the key block; the right sheet has fourteen. The inks are laid in an order chosen to
  redraw few edges, not from light to dark, and each layer covers every later one. A layer is empty where its
  ink has no patch big enough for that level: `sky` in this sheet's `rough`. These traces are larger than the
  others here: up to 450 KB, against 300 KB. Layers, bottom up: `paper`, `red`, `bone`, `peach`, `straw`, `gold`, `rust`, `shade`, `mist`, `ash`, `grey`, `black`, `dusk`, `blue`, `deep`, `sky`, `line`.

## takiyasha-centre.*.trace.json.gz

- **Work:** the centre sheet of Kuniyoshi's triptych, the skull over Mitsukuni and his retainer; see
  `takiyasha-left.*.trace.json.gz` above.
- **Source:** the same object and the same file as `takiyasha-left.*.trace.json.gz`, above.
- **Licence:** CC0 1.0, as for `takiyasha-left.*.trace.json.gz`.
- **Traced:** 2026-12-07 by `scripts/trace_art.py takiyasha-centre`, with the settings its `takiyasha-centre`
  entry holds and ImageMagick 7.1.2-36, at four levels of detail:
  - `takiyasha-centre.rough.trace.json.gz`: 93,911 bytes, SHA-256 `8156feb0c680396cdcacbefc9c94f62ecc5e1c354e7ab81817b086c8d331349b`
  - `takiyasha-centre.low.trace.json.gz`: 172,118 bytes, SHA-256 `1f1c4a47bfa2ab51c28148926991866567dce983d170bc1e140b993fe127a559`
  - `takiyasha-centre.medium.trace.json.gz`: 240,036 bytes, SHA-256 `792855ae216139f716345fae03675f86761cce5fdaaa23811bf4943d1289f4b4`
  - `takiyasha-centre.high.trace.json.gz`: 279,375 bytes, SHA-256 `11ad9df87ef5d836e6d0c4e170b90fd8ad5080a5324916c42b31bd85fe4c4352`

  Layers, bottom up: `sky`, `peach`, `straw`, `paper`, `bone`, `mist`, `gold`, `shade`, `ash`, `grey`, `dusk`, `black`, `rust`, `red`, `blue`, `deep`, `line`.

## takiyasha-right.*.trace.json.gz

- **Work:** the right sheet of Kuniyoshi's triptych, the spectre's ribcage; see `takiyasha-left.*.trace.json.gz`
  above.
- **Source:** the same object and the same file as `takiyasha-left.*.trace.json.gz`, above.
- **Licence:** CC0 1.0, as for `takiyasha-left.*.trace.json.gz`.
- **Traced:** 2026-12-07 by `scripts/trace_art.py takiyasha-right`, with the settings its `takiyasha-right` entry
  holds and ImageMagick 7.1.2-36, at four levels of detail:
  - `takiyasha-right.rough.trace.json.gz`: 54,107 bytes, SHA-256 `d7c436484b3884417ceb29819e01b2d836d669547904cb9b7aa52c8278c356d1`
  - `takiyasha-right.low.trace.json.gz`: 100,449 bytes, SHA-256 `ee5d01f26a3e4d661912f63f3890bb76a9dec37a3c8da70dd504c538edd6638c`
  - `takiyasha-right.medium.trace.json.gz`: 142,519 bytes, SHA-256 `13f977e80670e9bbea7290e3099825f39fc92da295a7d232a8db3ffb04742923`
  - `takiyasha-right.high.trace.json.gz`: 167,604 bytes, SHA-256 `3a873062cb2578ee2af0c3f85f29b9c1bf3c77841f6f6d21c4834186ad6318a4`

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
  - `red-fuji.rough.trace.json.gz`: 60,890 bytes, SHA-256 `20a3a5ebd81575e4a0264291af06d1e2ab9ae19af51b5af5a9a47fe28ae30b62`
  - `red-fuji.low.trace.json.gz`: 122,172 bytes, SHA-256 `e5042e473f8219b96ed4bf4ea14439b6ffcb5fe38bd97eed292fb470915bbf84`
  - `red-fuji.medium.trace.json.gz`: 205,813 bytes, SHA-256 `8d04549dee2c543013e2809af3fd42fe8215399c9d9954f18dbb1716f660ed47`
  - `red-fuji.high.trace.json.gz`: 261,435 bytes, SHA-256 `0917d1390aaca17d795b6f128aa6f3893ef5a4768667f15063a62c91c02837ec`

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
  - `young-woman.rough.trace.json.gz`: 19,607 bytes, SHA-256 `09649c1cb92f734fb3a52cd28189db4c7a3873ce2d12a50be0fbd3b7980875fd`
  - `young-woman.low.trace.json.gz`: 28,370 bytes, SHA-256 `efabcab3e361e271b5e8ddf0661e3e43c1a42d517e4ca06ae611ba6645724c2b`
  - `young-woman.medium.trace.json.gz`: 39,339 bytes, SHA-256 `19ac97ed04d7a38fd7b000ae217a53b49b03f678fa3f0f73cbddfe469978f138`
  - `young-woman.high.trace.json.gz`: 58,238 bytes, SHA-256 `06572e304044ad1abc164d8f65c54ee9bc67d76778de29ec18b9a23bdc40687a`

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
  - `wheat-field.rough.trace.json.gz`: 104,770 bytes, SHA-256 `65172214c1d5445bac1e626b7b3222cfee1ea79656fe3c673c7cf30b207c6a40`
  - `wheat-field.low.trace.json.gz`: 152,924 bytes, SHA-256 `7c286cd1a6c4ac714f8a1ddb60058c070672446136f9e9e62962d82c73d53089`
  - `wheat-field.medium.trace.json.gz`: 203,849 bytes, SHA-256 `c84dc287f28bc74918a50623d24aab1e5def9cabbf7646aad6a5a6d244633379`
  - `wheat-field.high.trace.json.gz`: 267,626 bytes, SHA-256 `196caa2bd9a3dbb6c23d74a9c6562ef07d23e9fad000530eda853fbb743ffa50`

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
  - `grande-jatte-study.rough.trace.json.gz`: 103,552 bytes, SHA-256 `d5149234c83eb5347c97487c9bebde6af7bc94b6330fd4b1de059a5e967b6c71`
  - `grande-jatte-study.low.trace.json.gz`: 143,056 bytes, SHA-256 `a7668cf634ccb9fbfbc939f45b0d5120f4fce27327ae2bfedb2f890a3358655c`
  - `grande-jatte-study.medium.trace.json.gz`: 193,693 bytes, SHA-256 `fb47503bf3480b88b68a559d4d065624d1293cc3c3d5b99c98f0b545d50b960b`
  - `grande-jatte-study.high.trace.json.gz`: 229,223 bytes, SHA-256 `bda6dcdeab97e6c1550923d9c6953442d46772172c211ddfd2fa333c8c56df85`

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
  - `rhinoceros.rough.trace.json.gz`: 78,315 bytes, SHA-256 `2f7fd90f05b2d73e0a383c2c70cd48cd478777a154dfb0a0619e62891b1a63d5`
  - `rhinoceros.low.trace.json.gz`: 133,270 bytes, SHA-256 `daf4d1f1c841ba96a6d849774e67c7d252be87e3c6a4c7462f350c4a90dc6cfc`
  - `rhinoceros.medium.trace.json.gz`: 204,117 bytes, SHA-256 `d05fa4321f939d6c12b8e9f49420a48b2bb5500ca7927c0f6af329d09f009b92`
  - `rhinoceros.high.trace.json.gz`: 258,370 bytes, SHA-256 `4aa1b6df65053acdc85af9a2f6f7044bc7900009fe69e14877f5bc7c0ff45b87`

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
  - `madame-x.rough.trace.json.gz`: 31,175 bytes, SHA-256 `e95d77c9562d8e304de9308124c0636cb6ec1f4b632d2486dea4d9d98269ffb7`
  - `madame-x.low.trace.json.gz`: 47,759 bytes, SHA-256 `bb547b3aa11bedcc2c77a850d89f03a92b9a55c335dc96ec7affaa2810169f79`
  - `madame-x.medium.trace.json.gz`: 67,579 bytes, SHA-256 `2c1657aa27eb6114ecdb9cdf6513b30cf18a34a48c5c4e03c107025dd17514b9`
  - `madame-x.high.trace.json.gz`: 94,242 bytes, SHA-256 `189f0fa11fe31670f523e2b65ff1bbc6724c9e5cffdce9e79b9f0485914f2bb7`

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
  - `sudden-shower.rough.trace.json.gz`: 64,921 bytes, SHA-256 `83cc2e01e592469dfea7ea74f7981d266ba26149f445fd2158da6e8a41f79f10`
  - `sudden-shower.low.trace.json.gz`: 126,228 bytes, SHA-256 `c817a61a8abf9f83bbac93de89b33f7982d759a8ec57f13ac1963cd18ef35f96`
  - `sudden-shower.medium.trace.json.gz`: 180,795 bytes, SHA-256 `b191eb9ac6785e80450803c1a5eb9ca06e7749fabc9473331f48c94f2bedb3af`
  - `sudden-shower.high.trace.json.gz`: 229,172 bytes, SHA-256 `26aa3aac778b3224d06df730a3e5135c586cb72e0b82878dc7862a2070c72046`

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
  - `harvesters.rough.trace.json.gz`: 141,670 bytes, SHA-256 `95ec7c250df9f1b0fb0baa98a73dfc33dbd35dd8a96dd6f4bc04ad03c91c2f5a`
  - `harvesters.low.trace.json.gz`: 207,946 bytes, SHA-256 `0a4f13213588898462ba6d0a147b377e0e0d0a7d904a3a2444f3983d133e8bdf`
  - `harvesters.medium.trace.json.gz`: 257,503 bytes, SHA-256 `4c3c12400c89f04598578dc3976b69d6f3421e70fe97252acd44cbc9000f87c1`
  - `harvesters.high.trace.json.gz`: 274,457 bytes, SHA-256 `feb83babbedd12cb243b9152e416dc7a38a745ffced8ae11996d521ca6b4d75f`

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
  - `mada-primavesi.rough.trace.json.gz`: 90,904 bytes, SHA-256 `e9f38c59005daff0aa228349aeac5a21d6d675aa6e14961cfc435fbfe432d1d5`
  - `mada-primavesi.low.trace.json.gz`: 156,829 bytes, SHA-256 `c02876a4a5a48e53d1b21c9fd6fcafb6b4bc5c801fee93de01cf0740f2fcf223`
  - `mada-primavesi.medium.trace.json.gz`: 218,613 bytes, SHA-256 `f7a3628da8af4ca08906fd476cd4f3cf022033652055649bc36a2f5b214da200`
  - `mada-primavesi.high.trace.json.gz`: 267,056 bytes, SHA-256 `89fb0c46fd13d45def4f1401314259d316ac4c9193c1d5764e3b90e610c53c04`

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
  - `dance-class.rough.trace.json.gz`: 105,862 bytes, SHA-256 `770ab900d10cb779ababc0b9f52149bbb64610a096833d695fc0715da45a2b5b`
  - `dance-class.low.trace.json.gz`: 155,226 bytes, SHA-256 `f12885689864f6862689fd1728830bbae7ab319d84bfd4604b70d87f4daece63`
  - `dance-class.medium.trace.json.gz`: 213,673 bytes, SHA-256 `c3bfea30e87c59ee3a21281fa14cc891978c23850cca3f5f2ed714157416bdd4`
  - `dance-class.high.trace.json.gz`: 255,481 bytes, SHA-256 `2bd8058dd81fd428c2f6f26da45c8afead9d62a1b65c51cd1984d408063cdea4`

  Thirteen layers, bottom up: twelve of the painting's tones from lightest to darkest (`white`, `tulle`, `skin`,
  `floor`, `wall`, `tan`, `wood`, `sage`, `red`, `brown`, `umber`, `dark`), each also covering the darker ones,
  and `line`. The photograph's levels and saturation are raised before its colours are mapped. A posterised
  reading of the painting, not a copy; the canvas's edges are cropped away.
