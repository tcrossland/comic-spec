# Artwork scans and traces

Artworks in the public domain that a strip quotes, by age or by their owner's dedication (see
[ADR 0003](../../../docs/design/0003-dedicated-artworks.md)): a scan, embedded in its SVG as a data URI (see
[ADR 0001](../../../docs/design/0001-embedded-artwork-scans.md)), or a trace of one, its colour blocks as layers of
vector paths (see [ADR 0002](../../../docs/design/0002-traced-artworks.md)). Every file here has an entry below
naming its source and licence; a test fails on a file without one. Three traces at the end are not in the public
domain: works in copyright, traced for the strip that parodies them and marked so under **Licence** (see
[ADR 0005](../../../docs/design/0005-works-in-copyright.md)). The repository's MIT licence doesn't cover them. Four of
Yoshida's prints are out of copyright in Japan and stated by their museum to be in the public domain, while a term
may still run in the United States: each one's entry names the year it ends (see
[ADR 0006](../../../docs/design/0006-works-a-museum-states-are-public-domain.md)). A trace is JSON, gzipped on disk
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
  The museum's server also sends the same picture in another file, a progressive JPEG with metadata
  (2,355,754 bytes, SHA-256 `530cef0c7f4b516e5a0aea566cbf2616711bfde0d2e341bb94b14756094d682a`), fetched 2026-12-28:
  it decodes to the same pixels and gives the same traces. Neither is kept here.
- **Licence:** Public Domain, as for `great-wave.jpg`.
- **Traced:** 2026-12-16 by `scripts/trace_art.py great-wave`, with the settings its `great-wave` entry holds and
  kento 0.1.0, at four levels of detail:
  - `great-wave.rough.trace.json.gz`: 69,876 bytes, SHA-256 `734eb1c014d094b312af0a7a017a30980682ab0cb3d43c54f47f5d21bdd6e862`
  - `great-wave.low.trace.json.gz`: 127,825 bytes, SHA-256 `7f446c0d1c3e1fae4a80e57af283538c7d910e07aa2b41ecbea5a6907e1cd4f8`
  - `great-wave.medium.trace.json.gz`: 199,433 bytes, SHA-256 `7c413368639e533a02b01510004058fd329060bc16df75fff94b007cf71c857e`
  - `great-wave.high.trace.json.gz`: 270,440 bytes, SHA-256 `d0370dc11d91b9b7d4e05a6f2c7789a1f136aae8db4d2aeeff5bfc1df479ef90`

  Eleven layers, bottom up: `paper`, `sky`, `pale`, `haze`, `wood`, `dusk`, `dark`, `mid`, `deep` (the colour
  blocks, each also covering the darker ones), `line` (the key block) and `spray` (the flecks over the dark
  water). `rough` and `low` are on the 800 × 538 frame the print is drawn in; `medium` and `high` are on a grid twice as fine.
  `scripts/trace_art.py great-wave --check` traces them again and compares.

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
  renderings on request, so a later fetch may differ by a few bytes and need this hash and the one in `scripts/artworks.toml` updated.
- **Licence:** Public Domain. The Commons page (read 2026-12-06) calls the file "a faithful photographic
  reproduction of a two-dimensional, public domain work of art", marks it with the Public Domain Mark 1.0, and
  notes that the contributor who retouched it released that work into the public domain. It adds that re-use
  of such reproductions may be restricted in some jurisdictions.
- **Traced:** 2026-12-16 by `scripts/trace_art.py mona-lisa`, with the settings its `mona-lisa` entry holds and
  kento 0.1.0, at four levels of detail:
  - `mona-lisa.rough.trace.json.gz`: 105,425 bytes, SHA-256 `3dbff0a90f44f8d553960c53cf908f08211c5a71426446dd4bf995425b3ba16f`
  - `mona-lisa.low.trace.json.gz`: 125,837 bytes, SHA-256 `4c6a3d78b915303415b1adbab08a4ffc94d20b8a3619826f1f95b8c92d9ae821`
  - `mona-lisa.medium.trace.json.gz`: 197,229 bytes, SHA-256 `16d5982fa1f3731ba5b7dcc11c876484098613b62da60706c860fe855e30ff8c`
  - `mona-lisa.high.trace.json.gz`: 276,820 bytes, SHA-256 `fac2cfc15e4b340905fe11c086715b66c3dcb513ecd531fe3ead0dd43cf730a4`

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
- **Traced:** 2026-12-16 by `scripts/trace_art.py pop-mona --source <the photograph>`, with the settings its
  `pop-mona` entry holds and kento 0.1.0, at four levels of detail:
  - `pop-mona.rough.trace.json.gz`: 95,489 bytes, SHA-256 `58f7e6c91994fea29f13d19803614405ad76418a1ced8c008c7a5ce2cf3dacce`
  - `pop-mona.low.trace.json.gz`: 128,676 bytes, SHA-256 `dc8d2b4b29ec60fb8ef6d5ebe351abe389d5d31b0cd010b340eb4cc221b6a54c`
  - `pop-mona.medium.trace.json.gz`: 198,688 bytes, SHA-256 `653bca03ebfa82206f838bd180e0ecde7286d78a98fd93730372a925becca76f`
  - `pop-mona.high.trace.json.gz`: 276,584 bytes, SHA-256 `7f6721029451f1051ffac4de573e4ad955a3039b0fbf99e1de547da68bc32d09`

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
- **Traced:** 2026-12-16 by `scripts/trace_art.py takiyasha-left`, with the settings its `takiyasha-left` entry
  holds and kento 0.1.0, at four levels of detail:
  - `takiyasha-left.rough.trace.json.gz`: 80,877 bytes, SHA-256 `12824d2b33537eb1fe1ec6f374373cd7a6eabeb2d7f91a8595deaa92c8ca9ca6`
  - `takiyasha-left.low.trace.json.gz`: 124,862 bytes, SHA-256 `a8cb8508f415118bba60d776875d603758ba2e7e8ec079f392589baa88f1499f`
  - `takiyasha-left.medium.trace.json.gz`: 192,571 bytes, SHA-256 `eadb4543cb3716a709006bfd6111a6902d6ef77d0e2693c6734ff77e37651ed7`
  - `takiyasha-left.high.trace.json.gz`: 329,770 bytes, SHA-256 `4ec0e7433fb8a875e3cbc71bce753badffa70bd2734e89f04749d7e58c315f5e`

  Sixteen inks and `line`, the key block; the right sheet has fourteen. The inks are laid in an order chosen to
  redraw few edges, not from light to dark, and each layer covers every later one. A layer is empty where its
  ink has no patch big enough for that level: `sky` in this sheet's `rough`. These traces are larger than the
  others here: up to 450 KB, against 300 KB. Layers, bottom up: `paper`, `red`, `bone`, `peach`, `straw`, `gold`, `rust`, `shade`, `mist`, `ash`, `grey`, `black`, `dusk`, `blue`, `deep`, `sky`, `line`.

## takiyasha-centre.*.trace.json.gz

- **Work:** the centre sheet of Kuniyoshi's triptych, the skull over Mitsukuni and his retainer; see
  `takiyasha-left.*.trace.json.gz` above.
- **Source:** the same object and the same file as `takiyasha-left.*.trace.json.gz`, above.
- **Licence:** CC0 1.0, as for `takiyasha-left.*.trace.json.gz`.
- **Traced:** 2026-12-16 by `scripts/trace_art.py takiyasha-centre`, with the settings its `takiyasha-centre`
  entry holds and kento 0.1.0, at four levels of detail:
  - `takiyasha-centre.rough.trace.json.gz`: 88,950 bytes, SHA-256 `d7cc866cc37a9abbdc72e6b885bfb4155861f763d668a94dd387fa00b08c7df2`
  - `takiyasha-centre.low.trace.json.gz`: 129,121 bytes, SHA-256 `d6bea93661176d3c254e15eb704efa23c44b3c9b9d1ae304490d045146432d00`
  - `takiyasha-centre.medium.trace.json.gz`: 199,473 bytes, SHA-256 `06d1e42da90d1f89ede3f23135bf6458e7919d4b86c16c551c9184b6def381ba`
  - `takiyasha-centre.high.trace.json.gz`: 277,888 bytes, SHA-256 `58990f58004d2e5a741c26fcc6add5e5268f07ce3c39dd9a5f38c81f9d71c045`

  Layers, bottom up: `sky`, `peach`, `straw`, `paper`, `bone`, `mist`, `gold`, `shade`, `ash`, `grey`, `dusk`, `black`, `rust`, `red`, `blue`, `deep`, `line`.

## takiyasha-right.*.trace.json.gz

- **Work:** the right sheet of Kuniyoshi's triptych, the spectre's ribcage; see `takiyasha-left.*.trace.json.gz`
  above.
- **Source:** the same object and the same file as `takiyasha-left.*.trace.json.gz`, above.
- **Licence:** CC0 1.0, as for `takiyasha-left.*.trace.json.gz`.
- **Traced:** 2026-12-16 by `scripts/trace_art.py takiyasha-right`, with the settings its `takiyasha-right` entry
  holds and kento 0.1.0, at four levels of detail:
  - `takiyasha-right.rough.trace.json.gz`: 74,012 bytes, SHA-256 `9b90f790166fa99a6e285a4be48e064e72a102465c8afd50d3ed49d365324174`
  - `takiyasha-right.low.trace.json.gz`: 125,561 bytes, SHA-256 `a0748210448057de299df3ffef028316ccb2dd1538c3ba6cdd41d5b01491b9fe`
  - `takiyasha-right.medium.trace.json.gz`: 197,872 bytes, SHA-256 `d5579a12dbb8e243c68f7bfed9e0ab5af159310c772eedc3adabf46ffef74bda`
  - `takiyasha-right.high.trace.json.gz`: 274,641 bytes, SHA-256 `0704316c718aedbab0fbeed26fccb84f74f33f9fbe90b61abf347fef2ec72c83`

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
- **Traced:** 2026-12-16 by `scripts/trace_art.py red-fuji`, with the settings its `red-fuji` entry holds and
  kento 0.1.0, at four levels of detail:
  - `red-fuji.rough.trace.json.gz`: 60,157 bytes, SHA-256 `eea6eb0447848e268142e60f39d160af0faa5e54650e5b3ad1d81024f9087a41`
  - `red-fuji.low.trace.json.gz`: 103,282 bytes, SHA-256 `260fa3bab0e36b1351b46e8894f47ae4b74891ecdc1cc3b5eeb30c930ed6fb92`
  - `red-fuji.medium.trace.json.gz`: 153,451 bytes, SHA-256 `1c03587de53e8ac7a23b4b3045cdad7ec61659a1f557fb5dee9c482bb85aa081`
  - `red-fuji.high.trace.json.gz`: 202,804 bytes, SHA-256 `416c0245fb9fd3db0c9d10464203bbbe20d7f91a543e3a2c48647a55f2b77065`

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
- **Traced:** 2026-12-16 by `scripts/trace_art.py young-woman`, with the settings its `young-woman` entry holds and
  kento 0.1.0, at four levels of detail:
  - `young-woman.rough.trace.json.gz`: 36,458 bytes, SHA-256 `573d7883f68ce2eee33e653ca359433d037bf29451d6eb179ce9dc72d0ccdb0a`
  - `young-woman.low.trace.json.gz`: 54,131 bytes, SHA-256 `62f8f65ffd88302966e176fca9af4e5d8e37fa2bf440a036c9be711077783191`
  - `young-woman.medium.trace.json.gz`: 83,321 bytes, SHA-256 `5405c2edb21be0331883f9acd45d669181db1806e967eabebf40a5da23a509ba`
  - `young-woman.high.trace.json.gz`: 114,539 bytes, SHA-256 `ef343ce94d909bb78e9b666bddfd138e622229e2e90b79d086c39d07b09f6932`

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
- **Traced:** 2026-12-16 by `scripts/trace_art.py wheat-field`, with the settings its `wheat-field` entry holds and
  kento 0.1.0, at four levels of detail:
  - `wheat-field.rough.trace.json.gz`: 103,747 bytes, SHA-256 `37b0deb06e4102f8d4600c1634f633d30e8591f651350d4aa56c508bb44d7de4`
  - `wheat-field.low.trace.json.gz`: 125,642 bytes, SHA-256 `4a00e4c45f0fe353a9ae76947b164a26fdb824a42d1196cb42d2211ba2ddc540`
  - `wheat-field.medium.trace.json.gz`: 192,034 bytes, SHA-256 `47e98f24bfc381721a3d5d74802924c29efcc63eba064b52555a29406db7dca5`
  - `wheat-field.high.trace.json.gz`: 263,667 bytes, SHA-256 `1581a7dbe14db868c7a63023016fdf337a36d10be88f3485a67557d6b1e19e27`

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
  The museum's server also sends the same picture in another file, with metadata
  (2,476,056 bytes, SHA-256 `451b2653e54c23af9e5062bea0f38abd01345b936fcaedf8649878b6bbda03e3`), fetched 2026-12-28:
  it decodes to the same pixels and gives the same traces. Neither is kept here.
- **Licence:** Public Domain, as the Met's collection page (read 2026-12-06) and its collection API
  (`isPublicDomain: true`) state it, under the Met's Open Access programme.
- **Traced:** 2026-12-16 by `scripts/trace_art.py grande-jatte-study`, with the settings its `grande-jatte-study` entry holds and
  kento 0.1.0, at four levels of detail:
  - `grande-jatte-study.rough.trace.json.gz`: 109,562 bytes, SHA-256 `6100873b37068557da3c5cc67140fa268eb9a1381b2ee613a968c4868014942a`
  - `grande-jatte-study.low.trace.json.gz`: 129,945 bytes, SHA-256 `44ca1dd8f093b17c7113fc3a312a586298153781292bb915a7d5a6aaf6a74c6d`
  - `grande-jatte-study.medium.trace.json.gz`: 198,136 bytes, SHA-256 `34596c9efb8bf9a480505c67671d86b799c5ce97927052f8a2979c7b0a3a6445`
  - `grande-jatte-study.high.trace.json.gz`: 277,468 bytes, SHA-256 `30ff52e41c7056474f2aa6067cdc8321dcd44efc683adb7af426adce1db2fab6`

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
- **Traced:** 2026-12-16 by `scripts/trace_art.py rhinoceros`, with the settings its `rhinoceros` entry holds and
  kento 0.1.0, at four levels of detail:
  - `rhinoceros.rough.trace.json.gz`: 84,015 bytes, SHA-256 `279be176f8c4c1f258ce5adbea5f9e741b33f63ea9190ab1696cfd794665631e`
  - `rhinoceros.low.trace.json.gz`: 128,892 bytes, SHA-256 `27cebdeeab542dd2e8ff33b646886791bb630611c13f337bc81dec0aac2a134e`
  - `rhinoceros.medium.trace.json.gz`: 199,191 bytes, SHA-256 `66bba92859567a8e61c25574d572951e8b8705cac1a8c308788514334c1b14b1`
  - `rhinoceros.high.trace.json.gz`: 277,153 bytes, SHA-256 `2e15814d9bba42411cde684998ed537f484d1547830dda44efa9620a9c91940b`

  Three layers, bottom up: `paper`, `tone` (a grey where the hatching is too close to draw line by line) and
  `ink` (the line). The five lines of letterpress above the animal are cropped away; the date, the title and
  Dürer's monogram stay.

## madame-x.*.trace.json.gz

- **Work:** John Singer Sargent, *Madame X (Virginie Amélie Avegno Gautreau)*, 1883–84, oil on canvas.
- **Source:** The Metropolitan Museum of Art, object 12127,
  <https://www.metmuseum.org/art/collection/search/12127>.
- **File:** traced from the museum's original, <https://images.metmuseum.org/CRDImages/ad/original/DP-29006-001.jpg>
  (2336 × 4000, 1,574,173 bytes, SHA-256 `ecab5a2ec286266f190149823b54cbbfb591f8fad7066c1ab86ef21f94fb9aeb`), fetched 2026-12-06.
  The museum's server also sends the same picture in another file, with metadata and a colour profile
  (1,595,886 bytes, SHA-256 `a0f92ccd4b66a76e7f6ddab6d39fa6dc0454f523cf0d05caeef9c70fa8c6e6c5`), fetched 2026-12-28:
  it decodes to the same pixels and gives the same traces. Neither is kept here.
- **Licence:** Public Domain, as the Met's collection page (read 2026-12-06) and its collection API
  (`isPublicDomain: true`) state it, under the Met's Open Access programme.
- **Traced:** 2026-12-16 by `scripts/trace_art.py madame-x`, with the settings its `madame-x` entry holds and
  kento 0.1.0, at four levels of detail:
  - `madame-x.rough.trace.json.gz`: 49,460 bytes, SHA-256 `55cf00cfcb57f4ee221a66e675a5d66da7d7a1fde664bcecb3ea42c685772dad`
  - `madame-x.low.trace.json.gz`: 75,109 bytes, SHA-256 `667f70ec442238e98c9882ddf02b76b21acfbdee52a4b73a3ec390f2fc49bc95`
  - `madame-x.medium.trace.json.gz`: 115,644 bytes, SHA-256 `0acef0f3db5ce0a321735e4998b3e574379bdbd625702e33aae06c779cac1729`
  - `madame-x.high.trace.json.gz`: 149,845 bytes, SHA-256 `efe222aeee62c6a5ee059fbd551318bf549beff39d0f1988ba25aa6a45442690`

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
- **Traced:** 2026-12-16 by `scripts/trace_art.py sudden-shower`, with the settings its `sudden-shower` entry holds and
  kento 0.1.0, at four levels of detail:
  - `sudden-shower.rough.trace.json.gz`: 83,431 bytes, SHA-256 `bbf0e543232dcfe9991d13468edff5edddd2fac557c8efa85a4fe5bad38a95b2`
  - `sudden-shower.low.trace.json.gz`: 129,217 bytes, SHA-256 `0920ee742142c311d48b382ad9867e94ed801dc864d1b657839c35eb260c8ec9`
  - `sudden-shower.medium.trace.json.gz`: 199,046 bytes, SHA-256 `2b15795ff7a5cb752053ea5b5e83be43a6dae700162768ac99fb1f76d4b01861`
  - `sudden-shower.high.trace.json.gz`: 275,983 bytes, SHA-256 `d88c8fe9ccf8d7ca1234387c47c10b7ce003b8cc31ced2636b30dad46cfc2042`

  Eleven layers, bottom up: the paper, nine inks from lightest to darkest (`tan`, `water`, `wood`, `brown`, `red`,
  `slate`, `grey`, `deep`, `black`), each also covering the darker ones, and `line`, the key block, which
  carries the rain. The sheet's margins are cropped away.

## glittering-sea.*.trace.json.gz

- **Work:** Yoshida Hiroshi, *Glittering Sea (Hikaru umi)*, from the series *The Inland Sea (Seto Naikai shū)*,
  1926, woodblock print.
- **Source:** Wikimedia Commons, *Hiroshi Yoshida, Hikaru umi, 1926.jpg*,
  <https://commons.wikimedia.org/wiki/File:Hiroshi_Yoshida,_Hikaru_umi,_1926.jpg>: the Library of Congress
  Prints and Photographs Division's scan of its impression (digital ID `jpd.02224`), restored by a Commons
  contributor.
- **File:** traced from Commons' original of that file,
  <https://upload.wikimedia.org/wikipedia/commons/4/40/Hiroshi_Yoshida%2C_Hikaru_umi%2C_1926.jpg>
  (6121 × 9087, 17,209,152 bytes, SHA-256 `2ca8c067b2997d1ae5168d5916c70071f80a6dee10a4a2e93478dbbae18d4b46`),
  fetched 2026-12-09. The original isn't kept here.
- **Licence:** Public Domain. Yoshida died in 1950 and the print was published in 1926: its copyright ended in
  Japan with 2000 (the author's life and 50 years, before the term was lengthened in 2018 for works still
  protected), in countries of life and 70 years with 2020, and in the United States with 2021 (95 years from
  publication). The Commons page (read 2026-12-09) calls the file "a faithful photographic reproduction of a
  two-dimensional, public domain work of art" and marks it as free of known restrictions under copyright law. It
  doesn't say on what terms the contributor's restoration was released. The Library of Congress's own record
  was not read.
- **Traced:** 2026-12-16 by `scripts/trace_art.py glittering-sea`, with the settings its `glittering-sea` entry
  holds and kento 0.1.0, at four levels of detail:
  - `glittering-sea.rough.trace.json.gz`: 42,313 bytes, SHA-256 `411261648d23b163d48781ecc28971c9cdf7ccd25295ec59dfa68f02e0a583b2`
  - `glittering-sea.low.trace.json.gz`: 79,581 bytes, SHA-256 `2f2f0082d768d42ec38a732e297c7e70db505df6e0290e1ace89fea3829f6936`
  - `glittering-sea.medium.trace.json.gz`: 142,087 bytes, SHA-256 `141409d8c7a78b023e76950da2d457720733f3856312d6b76427088630c8ec65`
  - `glittering-sea.high.trace.json.gz`: 190,253 bytes, SHA-256 `55a8e5dc4cf9dcd6e463799c0d927b84f3235f437f8e22f115a0e4ab71ab0a0d`

  Eighteen layers, bottom up: the paper, fifteen inks from lightest to darkest (`glint`, `blush`, `mint`,
  `sand`, `haze`, `grey`, `sea`, `hull`, `teal`, `slate`, `dusk`, `blue`, `sail`, `deep`, `black`), each also
  covering the darker ones, `line`, the key block (the boats' outlines and the dark ripples), and `spray`, the
  glints of light on the water, which `rough` has none of. The sheet's margins are cropped away. The sea and
  the sky are printed graded and come out as bands.

## sailing-boats-evening.*.trace.json.gz

- **Work:** Yoshida Hiroshi, *Sailing Boats: Evening (Hansen, yū)*, from *The Inland Sea Series (Seto naikai shū)*,
  1926, woodblock print.
- **Source:** Minneapolis Institute of Art, accession 2013.29.389, <https://collections.artsmia.org/art/117464>.
- **File:** traced from the museum's full-size image,
  <https://img.artsmia.org/web_objects_cache/117000/400/60/117464/mia_9001768_full.jpg>
  (9654 × 13036, 21,639,056 bytes, SHA-256 `04fefdcf3b7d442f727e5fff914f532d7ae11e970d91c37ee663f3a392500187`),
  fetched 2026-12-09. The original isn't kept here.
- **Licence:** Public Domain, as the museum states it: its page for the print (read 2026-12-09) gives "Rights: Public
  Domain". Yoshida died in 1950: the print's copyright ended in Japan with 2000 (the author's life and 50 years,
  before the term was lengthened in 2018 for works still protected) and in countries of life and 70 years with 2020.
  It was published in 1926, so its term in the United States (95 years from publication) ended with 2021.
- **Traced:** 2026-12-16 by `scripts/trace_art.py sailing-boats-evening`, with the settings its
  `sailing-boats-evening` entry holds and kento 0.1.0, at four levels of detail:
  - `sailing-boats-evening.rough.trace.json.gz`: 30,842 bytes, SHA-256 `972fef8f6c8d1b265fa4a733cdc4506e0158e0c4f37e05644cf354ce2aa197ff`
  - `sailing-boats-evening.low.trace.json.gz`: 58,231 bytes, SHA-256 `44c9d88c4f1c8438dc7a5c5d2c378698aed916be057be1c13e544a27a52126bb`
  - `sailing-boats-evening.medium.trace.json.gz`: 94,020 bytes, SHA-256 `e14bf62d966c9b26ebb53d3091fbcbc1fe3e03e2c96aea18783a956c0a958b4b`
  - `sailing-boats-evening.high.trace.json.gz`: 119,194 bytes, SHA-256 `126293abe0e6fa2058ca7e240a2004c7fc0c8e123215104b0b02f0c384f98f81`

  Thirteen layers, bottom up: twelve inks from `glow`, the sky's light, to `dark` (`blush`, `peach`, `rose`, `mauve`, `lilac`,
  `dusk`, `wood`, `slate`, `hull`, `shadow`), each also covering the darker ones, and `line`, the key block (the
  masts, the rigging and the ripples). The sheet's margins are cropped away. The sky and the sea are printed graded
  and come out as bands.

## sailing-boats-night.*.trace.json.gz

- **Work:** Yoshida Hiroshi, *Sailing Boats: Night (Hansen, yoru)*, from *The Inland Sea Series (Seto naikai shū)*,
  1926, woodblock print.
- **Source:** Minneapolis Institute of Art, accession 87.85.50, <https://collections.artsmia.org/art/58666>.
- **File:** traced from the museum's full-size image,
  <https://img.artsmia.org/web_objects_cache/058000/600/60/58666/mia_9001769_full.jpg>
  (9649 × 12988, 29,448,070 bytes, SHA-256 `dbca0890eb6db9ebeb8e7d0d55b143e168db6de2e6800b538553afdca56fbdb1`),
  fetched 2026-12-09. The original isn't kept here.
- **Licence:** Public Domain, as the museum states it: its page for the print (read 2026-12-09) gives "Rights: Public
  Domain". Yoshida died in 1950: the print's copyright ended in Japan with 2000 (the author's life and 50 years,
  before the term was lengthened in 2018 for works still protected) and in countries of life and 70 years with 2020.
  It was published in 1926, so its term in the United States (95 years from publication) ended with 2021.
- **Traced:** 2026-12-16 by `scripts/trace_art.py sailing-boats-night`, with the settings its `sailing-boats-night`
  entry holds and kento 0.1.0, at four levels of detail:
  - `sailing-boats-night.rough.trace.json.gz`: 11,152 bytes, SHA-256 `ff7c9a2a3e45feb3be087587a79ff43fe640f1ad493b2ca60a0396ec5ab58d9f`
  - `sailing-boats-night.low.trace.json.gz`: 21,131 bytes, SHA-256 `b003fe3525975e9901327aaf475dafb446f5abbd67300cfc8dcb5998add0ba0e`
  - `sailing-boats-night.medium.trace.json.gz`: 38,544 bytes, SHA-256 `62c80338e0563d385babdd1e68b78054ec3b67022dfda1e6494c8e6a70e9787a`
  - `sailing-boats-night.high.trace.json.gz`: 52,489 bytes, SHA-256 `fd984b62fd4eb41b8400e51f91e6e1111c7f5e13326cfdbb1a87a74b61d1b2f3`

  Nine layers, bottom up: seven inks from the lit `sail` to `dark` (`glow`, `jade`, `sea`, `night`, `hull`), each also
  covering the darker ones, `line`, the key block, and `spray`, the lamps along the far shore and their glints by the
  hull. The sheet's margins are cropped away.

## sailing-boats-mist.*.trace.json.gz

- **Work:** Yoshida Hiroshi, *Sailing Boats: Mist (Hansen, kiri)*, from *The Inland Sea Series (Seto naikai shū)*,
  1926, woodblock print.
- **Source:** Minneapolis Institute of Art, accession 87.85.49, <https://collections.artsmia.org/art/58315>.
- **File:** traced from the museum's full-size image,
  <https://img.artsmia.org/web_objects_cache/058000/300/10/58315/mia_9001767_full.jpg>
  (9970 × 12767, 25,032,330 bytes, SHA-256 `f09ca413d14be4d664144ef26f64a5012a19a6f5387045998da487dffdf7ed82`),
  fetched 2026-12-09. The original isn't kept here.
- **Licence:** Public Domain, as the museum states it: its page for the print (read 2026-12-09) gives "Rights: Public
  Domain". Yoshida died in 1950: the print's copyright ended in Japan with 2000 (the author's life and 50 years,
  before the term was lengthened in 2018 for works still protected) and in countries of life and 70 years with 2020.
  It was published in 1926, so its term in the United States (95 years from publication) ended with 2021.
- **Traced:** 2026-12-16 by `scripts/trace_art.py sailing-boats-mist`, with the settings its `sailing-boats-mist`
  entry holds and kento 0.1.0, at four levels of detail:
  - `sailing-boats-mist.rough.trace.json.gz`: 22,426 bytes, SHA-256 `de1d686ccf37ff040757e364eff00d864370b7cf85dad0a500e22ea8465b5006`
  - `sailing-boats-mist.low.trace.json.gz`: 56,426 bytes, SHA-256 `06e48cbf6d22aeefae82227b566018794faa15335e36522670bcff86400e85d2`
  - `sailing-boats-mist.medium.trace.json.gz`: 108,709 bytes, SHA-256 `f64ccb5594801c1b58433ba00f2f56bee20d18e551801cf9d332900317a1765c`
  - `sailing-boats-mist.high.trace.json.gz`: 140,803 bytes, SHA-256 `f201ab97b613721b5c7a808905b1dd23ccd5c0526b9a8634aa2b9cbdb30e5618`

  Eight layers, bottom up: the paper, six inks from `haze` to `dark` (`grey`, `sail`, `shade`, `hull`), each also
  covering the darker ones, and `line`, the key block. The sheet's margins are cropped away. The fog is two tones
  where the print grades one.

## taj-mahal-mist.*.trace.json.gz

- **Work:** Yoshida Hiroshi, *The Taj Mahal in Morning Mist, No. 5 (Taji Maharu no asagiri dai-go)*, from the untitled
  series known as *India and Southeast Asia*, 1932, woodblock print.
- **Source:** Minneapolis Institute of Art, accession 87.85.24, <https://collections.artsmia.org/art/58320>.
- **File:** traced from the museum's full-size image,
  <https://img.artsmia.org/web_objects_cache/058000/300/20/58320/mia_25161b_full.jpg>
  (2718 × 1965, 955,938 bytes, SHA-256 `3375fb8556c46da25c381dfb7d1637f1c660d29e760788c21b9d55f5ee40637c`),
  fetched 2026-12-09. The original isn't kept here.
- **Licence:** Public Domain, as the museum states it: its page for the print (read 2026-12-09) gives "Rights: Public
  Domain". Yoshida died in 1950: the print's copyright ended in Japan with 2000 (the author's life and 50 years,
  before the term was lengthened in 2018 for works still protected) and in countries of life and 70 years with 2020.
  The print was published in 1932, so in the United States, where the term for a foreign work of that year is 95 years
  from publication if its copyright was restored in 1996, it may be protected to the end of 2027; the museum's
  statement is the ground it is used on here.
- **Traced:** 2026-12-16 by `scripts/trace_art.py taj-mahal-mist`, with the settings its `taj-mahal-mist` entry holds
  and kento 0.1.0, at four levels of detail:
  - `taj-mahal-mist.rough.trace.json.gz`: 49,612 bytes, SHA-256 `b00f20c717ce37aaf68500728f4471e299d9a27574a7d6da7be9990fc8d5107c`
  - `taj-mahal-mist.low.trace.json.gz`: 82,348 bytes, SHA-256 `7dd1a89b4b1330fd4fec35827aec197a07cc078006281bf71d2ccb6849ed85b7`
  - `taj-mahal-mist.medium.trace.json.gz`: 127,116 bytes, SHA-256 `00293fcda7ccd1653fa4b31c16c70a5b3b22c50faa9027c94391d74837ec20cb`
  - `taj-mahal-mist.high.trace.json.gz`: 174,351 bytes, SHA-256 `f65a1dc533b3c1b2c69d920d46df86b7dbe8ad5ec02dc72817de2066706eb4a5`

  Seventeen layers, bottom up: the paper, fifteen inks (`sand`, `haze`, `mist`, `marble`, `terrace`, `stone`, `gold`,
  `shade`, `pink`, `orange`, `coat`, `rust`, `slate`, `maroon`, `dark`), each also covering the darker ones, and
  `line`, the key block. `maroon` is drawn only on the figures and their reflections. The scan's colour is lifted
  before the inks are found. The sheet's margins are cropped away. The sky is printed graded and comes out as bands.

## hirosaki-castle.*.trace.json.gz

- **Work:** Yoshida Hiroshi, *Hirosaki Castle (Hirosaki jō)*, from *Eight Scenes of Cherry Blossom (Sakura hachidai)*,
  1935, woodblock print.
- **Source:** Minneapolis Institute of Art, accession 2003.241.11, <https://collections.artsmia.org/art/63285>.
- **File:** traced from the museum's full-size image,
  <https://img.artsmia.org/web_objects_cache/063000/200/80/63285/mia_7007163_full.jpg>
  (4841 × 7034, 7,313,278 bytes, SHA-256 `5c638da81846d00f558982ee44a3843ee3f8eeca5449b1511d12006e274ef065`),
  fetched 2026-12-09. The original isn't kept here.
- **Licence:** Public Domain, as the museum states it: its page for the print (read 2026-12-09) gives "Rights: Public
  Domain". Yoshida died in 1950: the print's copyright ended in Japan with 2000 (the author's life and 50 years,
  before the term was lengthened in 2018 for works still protected) and in countries of life and 70 years with 2020.
  The print was published in 1935, so in the United States, where the term for a foreign work of that year is 95 years
  from publication if its copyright was restored in 1996, it may be protected to the end of 2030; the museum's
  statement is the ground it is used on here.
- **Traced:** 2026-12-16 by `scripts/trace_art.py hirosaki-castle`, with the settings its `hirosaki-castle` entry
  holds and kento 0.1.0, at four levels of detail:
  - `hirosaki-castle.rough.trace.json.gz`: 80,283 bytes, SHA-256 `17ce9a464cda18a20c95e5e8b72fa0eef1567fa20e280451daf2abe67ac634bf`
  - `hirosaki-castle.low.trace.json.gz`: 124,372 bytes, SHA-256 `ac902c33120cd275756902a28e0132eb8b3a46beefc45dd37991693919f1391a`
  - `hirosaki-castle.medium.trace.json.gz`: 192,019 bytes, SHA-256 `180fdf5e8fbea9aab928ffaf2d1ea13f2936332d82c25ab8d9e01d3c2db5f1ce`
  - `hirosaki-castle.high.trace.json.gz`: 279,200 bytes, SHA-256 `e99be9bf1bd8a1bc9b553a946cff1a357040b9dcf43e7efa4d77d5b7f008e8a4`

  Eleven layers, bottom up: ten inks from `sky` to `brown` (`cream`, `ochre`, `moss`, `peach`, `sage`, `amber`,
  `slate`, `rust`), each also covering the darker ones, and `line`, the key block, which `rough` has none of. The
  scan's colour is lifted before the inks are found. The sheet's margins and the printed border are cropped away. The
  blossom is far coarser than the print's at every level: single flowers are lost, and the hanging sprays are patches.

## yomei-gate.*.trace.json.gz

- **Work:** Yoshida Hiroshi, *Yōmei Gate (Yōmeimon)*, 1937, woodblock print.
- **Source:** Minneapolis Institute of Art, accession 2013.29.437, <https://collections.artsmia.org/art/117518>.
- **File:** traced from the museum's full-size image,
  <https://img.artsmia.org/web_objects_cache/117000/500/10/117518/mia_7007092_full.jpg>
  (4756 × 7034, 7,178,709 bytes, SHA-256 `a8ad2372acb6aacad794d35e93c6f3cc47dd9cec4e0cc62bec25380fdc7837b0`),
  fetched 2026-12-09. The original isn't kept here.
- **Licence:** Public Domain, as the museum states it: its page for the print (read 2026-12-09) gives "Rights: Public
  Domain". Yoshida died in 1950: the print's copyright ended in Japan with 2000 (the author's life and 50 years,
  before the term was lengthened in 2018 for works still protected) and in countries of life and 70 years with 2020.
  The print was published in 1937, so in the United States, where the term for a foreign work of that year is 95 years
  from publication if its copyright was restored in 1996, it may be protected to the end of 2032; the museum's
  statement is the ground it is used on here.
- **Traced:** 2026-12-16 by `scripts/trace_art.py yomei-gate`, with the settings its `yomei-gate` entry holds and
  kento 0.1.0, at four levels of detail:
  - `yomei-gate.rough.trace.json.gz`: 92,475 bytes, SHA-256 `4cb59e380ddd4d07bb12fe18bfdc73be1c9feac9af5a85a42a82a1a2bd69057c`
  - `yomei-gate.low.trace.json.gz`: 128,988 bytes, SHA-256 `64c67cea0c358f328de8ac7e31fc2b6b9d09a416dcd12a941671ea1f81271757`
  - `yomei-gate.medium.trace.json.gz`: 198,601 bytes, SHA-256 `34a25b67e29bebc75e3c41ae8657b2c4ecd561eb990fb76eb00c8608578db516`
  - `yomei-gate.high.trace.json.gz`: 276,106 bytes, SHA-256 `1143f80d36b7476232b35a81c805f9f616878321c6ab17d3d1dbbf707a8e82bd`

  Seventeen layers, bottom up: sixteen inks from `sky` to `dark` (`sand`, `stone`, `gold`, `tan`, `sage`, `wood`,
  `orange`, `moss`, `amber`, `clay`, `green`, `rust`, `slate`, `brown`), each also covering the darker ones, and
  `line`, the key block, which `rough` has none of. The scan's colour is lifted before the inks are found. The
  sheet's margins are cropped away. The carving under the eaves is patches at every level.

## toshogu-shrine.*.trace.json.gz

- **Work:** Yoshida Hiroshi, *Tōshōgū Shrine (Tōshōgū)*, 1937, woodblock print.
- **Source:** Indianapolis Museum of Art at Newfields, accession 2000.305,
  <https://collections.discovernewfields.org/art/artwork/72168>.
- **File:** traced from the museum's full-size image, as its IIIF server gives it,
  <https://iiif.discovernewfields.org/iiif/3/72168-28d90ba8f40488d9/full/max/0/default.jpg>
  (2973 × 4432, 1,939,470 bytes, SHA-256 `ad4f3d9e1b95d5dc0617da8335aa92ecd89157e772b41c5460374cd3ad62947f`),
  fetched 2026-12-09. The original isn't kept here. The server derives the file on request, so a later fetch may
  fail the hash check; the original, with this hash, is then needed, given with `--source`.
- **Licence:** Public Domain, as the museum states it: its page for the print (read 2026-12-09) gives "Copyright:
  Public Domain", with a rightsstatements.org mark of no copyright in the United States, which is the museum's reading and not
  a ruling on a restored term. Yoshida died in 1950: the
  print's copyright ended in Japan with 2000 (the author's life and 50 years, before the term was lengthened in
  2018 for works still protected) and in countries of life and 70 years with 2020. The print was published in 1937,
  so in the United States, where the term for a foreign work of that year is 95 years from publication if its
  copyright was restored in 1996, it may be protected to the end of 2032; the museum's statement is the ground it
  is used on here.
- **Traced:** 2026-12-16 by `scripts/trace_art.py toshogu-shrine`, with the settings its `toshogu-shrine` entry
  holds and kento 0.1.0, at four levels of detail:
  - `toshogu-shrine.rough.trace.json.gz`: 79,333 bytes, SHA-256 `2e7cf8138b1e3bea299206ad3ecfb4bd75f2afaeefa27f92b142510aeb269c46`
  - `toshogu-shrine.low.trace.json.gz`: 128,891 bytes, SHA-256 `2703510ca26466ba4501713061cf2383df211eca53478e0bb330c018aeb74b4c`
  - `toshogu-shrine.medium.trace.json.gz`: 198,409 bytes, SHA-256 `986671611cd7495fbe7b0b7bd411992e3c52f3199e9887a426bd7e9e463519d5`
  - `toshogu-shrine.high.trace.json.gz`: 277,468 bytes, SHA-256 `da9008194227b167eda61459450153a3e048699cc7dcb38b048a81cbf583dc9d`

  Fifteen layers, bottom up: fourteen inks from `sky` to `dark` (`sand`, `mist`, `stone`, `gold`, `taupe`, `blue`,
  `bark`, `red`, `moss`, `pine`, `rust`, `slate`), each also covering the darker ones, and `line`, the key block.
  The scan's colour is lifted before the inks are found, and `moss` and `pine` are set greener than the scan's
  greys. The sheet's margins are cropped away. The cedars' foliage is patches at every level.

## harvesters.*.trace.json.gz

- **Work:** Pieter Bruegel the Elder, *The Harvesters*, 1565, oil on oak.
- **Source:** The Metropolitan Museum of Art, object 435809,
  <https://www.metmuseum.org/art/collection/search/435809>.
- **File:** traced from the museum's original, <https://images.metmuseum.org/CRDImages/ep/original/DP119115.jpg>
  (3811 × 2809, 3,030,733 bytes, SHA-256 `3d2a611f7787bee1a38ba1e9976535ea5497c2e4a26cd52ae2142c5f74dc6a49`), fetched 2026-12-07.
  The original isn't kept here.
- **Licence:** Public Domain, as the Met's collection page (read 2026-12-07) and its collection API
  (`isPublicDomain: true`) state it, under the Met's Open Access programme.
- **Traced:** 2026-12-16 by `scripts/trace_art.py harvesters`, with the settings its `harvesters` entry holds and
  kento 0.1.0, at four levels of detail:
  - `harvesters.rough.trace.json.gz`: 103,671 bytes, SHA-256 `a5f8b640a3a09de6d3c5cc24a9b7b8fccce65766d6f04a0dcd6bd10233dcc9c9`
  - `harvesters.low.trace.json.gz`: 127,434 bytes, SHA-256 `44b2ef178374573e8da1ce8edb4855d78f26b0d91a82ee6c2626f70d7eb34e9c`
  - `harvesters.medium.trace.json.gz`: 194,955 bytes, SHA-256 `afddc003beb2e42dce26d12824ad443c2695b38e2bb1939bde92180c0d07138e`
  - `harvesters.high.trace.json.gz`: 270,703 bytes, SHA-256 `176359f1ce060e0bf8d7a7b08cea5fc88b44aa2b009e91a6f8427b72f7bde8f9`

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
- **Traced:** 2026-12-16 by `scripts/trace_art.py mada-primavesi`, with the settings its `mada-primavesi` entry holds and
  kento 0.1.0, at four levels of detail:
  - `mada-primavesi.rough.trace.json.gz`: 79,494 bytes, SHA-256 `496759e3002f2c4b4a75856a720a0ae56ecb11ae448b9eb01b998febab4781ec`
  - `mada-primavesi.low.trace.json.gz`: 128,570 bytes, SHA-256 `887f0230dbef55c66936930c6a242b3b4adb5f5fb7fa6a6b66f335051ce04b9f`
  - `mada-primavesi.medium.trace.json.gz`: 199,146 bytes, SHA-256 `4d01d43c434a9e5aed0a46ff6c5ab02b59baf44807fe3db70e29c5df5d5bba8f`
  - `mada-primavesi.high.trace.json.gz`: 277,979 bytes, SHA-256 `1a95d48e72d26ca2f13959227edd56d042d29d1adfdd975aaa275dad600e0e37`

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
- **Traced:** 2026-12-16 by `scripts/trace_art.py dance-class`, with the settings its `dance-class` entry holds and
  kento 0.1.0, at four levels of detail:
  - `dance-class.rough.trace.json.gz`: 101,111 bytes, SHA-256 `3a93c8a1eda7ad81f75be3621e49c40f32b3b508d2d218f64c37c1a84513c7c0`
  - `dance-class.low.trace.json.gz`: 119,333 bytes, SHA-256 `c0510d29d02485a86d6023059f75836b63add2adb4aa8d4a9c485ce5f296389c`
  - `dance-class.medium.trace.json.gz`: 188,487 bytes, SHA-256 `1839f06e4f9b58359ef3214ce9135433704a4d210b150e1e6cab0de730dd41cc`
  - `dance-class.high.trace.json.gz`: 263,986 bytes, SHA-256 `dd2990c9001db41fc13e7030f2543312161d10ca6894518dd464c0c88163a1d1`

  Thirteen layers, bottom up: twelve of the painting's tones from lightest to darkest (`white`, `tulle`, `skin`,
  `floor`, `wall`, `tan`, `wood`, `sage`, `red`, `brown`, `umber`, `dark`), each also covering the darker ones,
  and `line`. The photograph's levels and saturation are raised before its colours are mapped. A posterised
  reading of the painting, not a copy; the canvas's edges are cropped away.

## soup-can.*.trace.json.gz

- **Work:** Andy Warhol, a painting of a can of Campbell's tomato soup, from the series he began in 1962.
- **Source:** an auction photograph of the canvas, found on Christie's website as
  `2010_NYR_02355_0012_000(andy_warhol_campbells_soup_can).jpg` (the lot's own page wasn't read). 2358 × 2919,
  1,842,075 bytes, SHA-256 `9e991560814aece25404f92206b67dcd7fd4b0ed24490dee79e33156a7e176d4`. It isn't kept
  here, and the script doesn't download it.
- **Licence:** none. The work is in copyright: Warhol died in 1987, and the can's label carries Campbell's trademarks. It is traced for the strip *Caldo*, which parodies
  it, and shown in that strip only ([ADR 0005](../../../docs/design/0005-works-in-copyright.md)). The
  repository's MIT licence doesn't cover these files, and they come down if the holder asks.
- **Traced:** 2026-12-16 by `scripts/trace_art.py soup-can --source <the file>`, with the settings its
  `soup-can` entry holds and kento 0.1.0, at four levels of detail:
  - `soup-can.rough.trace.json.gz`: 26,202 bytes, SHA-256 `8faf904a424d6f3a586439c43ce6fc8046eb933913a45380343f379983022993`
  - `soup-can.low.trace.json.gz`: 49,543 bytes, SHA-256 `048350bdab481215f728bd9dd29d94179122fa78a71afd6207601fcdca6c4132`
  - `soup-can.medium.trace.json.gz`: 86,064 bytes, SHA-256 `43b847a2bc37c93a4f9a890a3ecf3bcc87ed19ea4878a341da1e7c031f52a59a`
  - `soup-can.high.trace.json.gz`: 112,328 bytes, SHA-256 `94ec974ee3aeeb3ed680d75f8aba7b64f56634aa613267f410463540dc80a0c7`

  Six layers, bottom up: the photograph's white margin (`paper`), the bare canvas (`canvas`), `gold`, `red` and
  `black`, each also covering the darker ones, and `line`. The fleurs-de-lis along the foot of the label break
  into specks.

## aneto-caldo.*.trace.json.gz

- **Work:** a one-litre carton of Aneto's *Caldo Natural de Verduras* (vegetable stock): green gingham, dark
  green lettering, a drawing of the vegetables and the recipe down one side.
- **Source:** a product photograph of the carton at an angle, from an Amazon listing,
  <https://m.media-amazon.com/images/I/71gbvDC+x3L._AC_SL1500_.jpg>, fetched 2026-12-08. 940 × 1500, 171,763
  bytes, SHA-256 `2fcef23710a2e847b76690b3c914c122c66d0bef024fd844c79d5cb3a7e87ab1`. It isn't kept here, and
  the script doesn't download it.
- **Licence:** none. The work is in copyright, the pack's design and its photograph both, and it carries Aneto's trademarks. It is traced for the strip *Caldo*, which parodies
  it, and shown in that strip only ([ADR 0005](../../../docs/design/0005-works-in-copyright.md)). The
  repository's MIT licence doesn't cover these files, and they come down if the holder asks.
- **Traced:** 2026-12-16 by `scripts/trace_art.py aneto-caldo --source <the file>`, with the settings its
  `aneto-caldo` entry holds and kento 0.1.0, at four levels of detail:
  - `aneto-caldo.rough.trace.json.gz`: 73,338 bytes, SHA-256 `b122e592b51ce9c8934ddb329219e94ded934fc47d01f5bd76034d3b6e2c13f2`
  - `aneto-caldo.low.trace.json.gz`: 114,923 bytes, SHA-256 `309eb03b933b59cf380674a3a76312f51f9c0fa9e58316347812378488c2c77c`
  - `aneto-caldo.medium.trace.json.gz`: 168,756 bytes, SHA-256 `b92bda16734201ad4e0910bb2c10ff6b91bca4d1b8949740d32eb29d02fc55fc`
  - `aneto-caldo.high.trace.json.gz`: 207,688 bytes, SHA-256 `48469459da9e9eeaf3a7f47cf1a46726d5c7f9cc9c5994ccd75fa9ca5d91cbcd`

  Nine layers, bottom up: the photograph's white ground (`paper`), seven greens from lightest to darkest
  (`pale`, `light`, `bright`, `mid`, `deep`, `shade`, `dark`), each also covering the darker ones, and `line`.
  The smallest print on the top flap is lost.

## avecrem.*.trace.json.gz

- **Work:** the front of a pack of ten Gallina Blanca *Avecrem* chicken stock cubes: a white hen, the name in red
  on yellow, and a photograph of a casserole.
- **Source:** a product picture of the pack's front, from an Amazon listing,
  <https://m.media-amazon.com/images/I/71Et2yFE8AL._AC_SL1500_.jpg>, fetched 2026-12-08. 1500 × 740, 114,763
  bytes, SHA-256 `9ead071803bac015a54c39e2c126866ad7ac0beca317841935efb6c3cc140f58`. It isn't kept here, and
  the script doesn't download it.
- **Licence:** none. The work is in copyright, the pack's design and its photograph both, and it carries Gallina Blanca's trademarks. It is traced for the strip *Caldo*, which parodies
  it, and shown in that strip only ([ADR 0005](../../../docs/design/0005-works-in-copyright.md)). The
  repository's MIT licence doesn't cover these files, and they come down if the holder asks.
- **Traced:** 2026-12-16 by `scripts/trace_art.py avecrem --source <the file>`, with the settings its
  `avecrem` entry holds and kento 0.1.0, at four levels of detail:
  - `avecrem.rough.trace.json.gz`: 35,588 bytes, SHA-256 `cd606b644463d2d014afe9d1c61ec83437111b2107bd62e05f7966801a44c4ee`
  - `avecrem.low.trace.json.gz`: 62,814 bytes, SHA-256 `0b1b0a16dfee2d156462aa4edc6074a390e305c541815bd93d2fc3facc88e2b9`
  - `avecrem.medium.trace.json.gz`: 90,301 bytes, SHA-256 `c3bb549475e99d809ba63f59413b6f015799d9b23aad9880c33ad1527f1148ea`
  - `avecrem.high.trace.json.gz`: 109,518 bytes, SHA-256 `b686a74c750267d3b7495532acc72b3684f282a3799b6b09c3317a8099fc8d8d`

  Thirteen layers, bottom up: twelve inks (`paper`, `steam`, `pale`, `yellow`, `crust`, `haze`, `sky`, `roast`,
  `band`, `sauce`, `navy`, `red`), each also covering the darker ones, and `line`. The flat areas trace cleanly;
  the casserole, a photograph, comes out as patches of brown, and its steam takes the crust's ink.
