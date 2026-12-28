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
- **Traced:** 2026-12-28 by `scripts/trace_art.py great-wave`, with the settings its `great-wave` entry holds and
  kento 0.8.0, at four levels of detail:
  - `great-wave.rough.trace.json.gz`: 69,855 bytes, SHA-256 `a2b931efa9e61defbccc9c947596ec0e1a065a6f48168d9d2c819455fa1356f3`
  - `great-wave.low.trace.json.gz`: 127,445 bytes, SHA-256 `810f53eb64dd9470a897d431b0dd0e6e23770c01ff450914d4ff5abb2b7d9533`
  - `great-wave.medium.trace.json.gz`: 199,886 bytes, SHA-256 `a462f9a105ef3100fbc9f8b508ab2dc30f663f600cc54c0db27b28f20f19bc9b`
  - `great-wave.high.trace.json.gz`: 270,230 bytes, SHA-256 `c14ac7cd9788f32c374970ef9d70fe835a2df9866317217670e2a1062ca05fbb`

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
- **Traced:** 2026-12-28 by `scripts/trace_art.py mona-lisa`, with the settings its `mona-lisa` entry holds and
  kento 0.8.0, at four levels of detail:
  - `mona-lisa.rough.trace.json.gz`: 105,120 bytes, SHA-256 `6252d0ff3eeee54034f6549f5946606f202145db9e55410b7e0f0a6efe9596db`
  - `mona-lisa.low.trace.json.gz`: 124,584 bytes, SHA-256 `2883ea4bd40d756172f6231ea5d2b9f0fbec95c94623b73efd464444377ff458`
  - `mona-lisa.medium.trace.json.gz`: 195,433 bytes, SHA-256 `cdba254cf42038ddd000901e798f0d6312633059dc61e07c66cccd91a8b2c7b0`
  - `mona-lisa.high.trace.json.gz`: 274,578 bytes, SHA-256 `b412c3d2c99c86332db40109a8bfd3e734713f0f1232faf28503ef72e6ab903d`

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
- **Traced:** 2026-12-28 by `scripts/trace_art.py pop-mona --source <the photograph>`, with the settings its
  `pop-mona` entry holds and kento 0.8.0, at four levels of detail:
  - `pop-mona.rough.trace.json.gz`: 95,933 bytes, SHA-256 `b3807f87dbaf34dd7aa24b2dc66962a2347115594cef63d159949730990bda32`
  - `pop-mona.low.trace.json.gz`: 128,678 bytes, SHA-256 `ac293f3d1bdde63ef5a2f7f613b726d3098110d200251b3c23c68ed4dab7b7d2`
  - `pop-mona.medium.trace.json.gz`: 198,812 bytes, SHA-256 `a3f547455e86da9ba37244cdab7df1a9974f76b35c4275a172e0bc28ec72cb0e`
  - `pop-mona.high.trace.json.gz`: 277,195 bytes, SHA-256 `48fe6003b230bf8a16dda4d1b4b9ba74c79d70b81cd9233cb7f47a76423ead7a`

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
- **Traced:** 2026-12-28 by `scripts/trace_art.py takiyasha-left`, with the settings its `takiyasha-left` entry
  holds and kento 0.8.0, at four levels of detail:
  - `takiyasha-left.rough.trace.json.gz`: 81,626 bytes, SHA-256 `5a0620bb5a10ed91d7ef15d0f69aaf057fc8da59596890b3270962267a5f73ad`
  - `takiyasha-left.low.trace.json.gz`: 129,976 bytes, SHA-256 `ac01a622a8b126a708d1972008e0df5fd1e1ce793847d3297c902479f037fc29`
  - `takiyasha-left.medium.trace.json.gz`: 197,164 bytes, SHA-256 `8148aac292eac2cb743d9019342f33f3a56f55cd9bdc0d486ca597b0e8dc1623`
  - `takiyasha-left.high.trace.json.gz`: 325,771 bytes, SHA-256 `85cc7d1a76135feab70e4e001eb0b48ee767f8ceefcff0edfb406f4592fcb241`

  Sixteen inks and `line`, the key block; the right sheet has fourteen. The inks are laid in an order chosen to
  redraw few edges, not from light to dark, and each layer covers every later one. A layer is empty where its
  ink has no patch big enough for that level: `sky` in this sheet's `rough`. These traces are larger than the
  others here: up to 450 KB, against 300 KB. Layers, bottom up: `paper`, `red`, `bone`, `peach`, `straw`, `gold`, `rust`, `shade`, `mist`, `ash`, `grey`, `black`, `dusk`, `blue`, `deep`, `sky`, `line`.

## takiyasha-centre.*.trace.json.gz

- **Work:** the centre sheet of Kuniyoshi's triptych, the skull over Mitsukuni and his retainer; see
  `takiyasha-left.*.trace.json.gz` above.
- **Source:** the same object and the same file as `takiyasha-left.*.trace.json.gz`, above.
- **Licence:** CC0 1.0, as for `takiyasha-left.*.trace.json.gz`.
- **Traced:** 2026-12-28 by `scripts/trace_art.py takiyasha-centre`, with the settings its `takiyasha-centre`
  entry holds and kento 0.8.0, at four levels of detail:
  - `takiyasha-centre.rough.trace.json.gz`: 88,546 bytes, SHA-256 `d7c90108460ae7f810815ed3ad4493a18b7a34aa4f660875b8b1a77f0e827e9e`
  - `takiyasha-centre.low.trace.json.gz`: 128,731 bytes, SHA-256 `ec2c5e035021a5c02c4e1a37f59a6f99d5361399fc645efd1d5ace76d24005bd`
  - `takiyasha-centre.medium.trace.json.gz`: 198,186 bytes, SHA-256 `6829f67ccb5181c0080ceaec8bbb5e86a8378a79bc9027b62db20c9791bf063d`
  - `takiyasha-centre.high.trace.json.gz`: 277,750 bytes, SHA-256 `0a476e7a694900f8c043d179e1ad295656742e1aa90ce464ea26435163d258bd`

  Layers, bottom up: `sky`, `peach`, `straw`, `paper`, `bone`, `mist`, `gold`, `shade`, `ash`, `grey`, `dusk`, `black`, `rust`, `red`, `blue`, `deep`, `line`.

## takiyasha-right.*.trace.json.gz

- **Work:** the right sheet of Kuniyoshi's triptych, the spectre's ribcage; see `takiyasha-left.*.trace.json.gz`
  above.
- **Source:** the same object and the same file as `takiyasha-left.*.trace.json.gz`, above.
- **Licence:** CC0 1.0, as for `takiyasha-left.*.trace.json.gz`.
- **Traced:** 2026-12-28 by `scripts/trace_art.py takiyasha-right`, with the settings its `takiyasha-right` entry
  holds and kento 0.8.0, at four levels of detail:
  - `takiyasha-right.rough.trace.json.gz`: 73,025 bytes, SHA-256 `9d6b825af83301f20d27267566ec31bc999c6a7e67aced5e20b90d08569dca2a`
  - `takiyasha-right.low.trace.json.gz`: 124,432 bytes, SHA-256 `d4980d9460e7594f6fb7173f6f503d49c94e7363e0e6180c5d561cfcb280aa77`
  - `takiyasha-right.medium.trace.json.gz`: 196,080 bytes, SHA-256 `73f054d639d8a1ba52f14b4a335c9895b9407ba2d0583573490a4a786395c171`
  - `takiyasha-right.high.trace.json.gz`: 273,025 bytes, SHA-256 `729943f66eec764b2d8e057b3aece186137147c37701ea97f44dfbabb2f19332`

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
- **Traced:** 2026-12-28 by `scripts/trace_art.py red-fuji`, with the settings its `red-fuji` entry holds and
  kento 0.8.0, at four levels of detail:
  - `red-fuji.rough.trace.json.gz`: 60,106 bytes, SHA-256 `4c18351b5b12c86d6b4e6fc1dcac9b484749eea44ece1bd6f84077c7da1a13b4`
  - `red-fuji.low.trace.json.gz`: 102,644 bytes, SHA-256 `ca5c24a6d6bcb4629c96086d81cf728b4401e71cdcd66168078fd34a9d6c52ea`
  - `red-fuji.medium.trace.json.gz`: 152,494 bytes, SHA-256 `072dd06550fa68f657c0d74f062345550e0e9750824ab8f44db9c70ed0842023`
  - `red-fuji.high.trace.json.gz`: 202,808 bytes, SHA-256 `f9a7a7e2500c0a3406d6b4aa3bca91b70015e68e7fbf27cf04507863a9f35e29`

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
- **Traced:** 2026-12-28 by `scripts/trace_art.py young-woman`, with the settings its `young-woman` entry holds and
  kento 0.8.0, at four levels of detail:
  - `young-woman.rough.trace.json.gz`: 36,588 bytes, SHA-256 `696428409bfde80e050c506cfc1c0b774c5ecbcf53cd86c1cf14e748411f6fa2`
  - `young-woman.low.trace.json.gz`: 54,727 bytes, SHA-256 `1b75e82881ffb58213054529a93780ea8046bfa0ed626b28fb36c52f8429eb4d`
  - `young-woman.medium.trace.json.gz`: 83,141 bytes, SHA-256 `a080138691f33b3eb22f804d0e9e8daef4ab000162be8b7d71b00966feff6bd0`
  - `young-woman.high.trace.json.gz`: 115,306 bytes, SHA-256 `141342898750622da882a9a1a0ee4ef6fa5906bf851574b066e4ac2e86e177c6`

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
- **Traced:** 2026-12-28 by `scripts/trace_art.py wheat-field`, with the settings its `wheat-field` entry holds and
  kento 0.8.0, at four levels of detail:
  - `wheat-field.rough.trace.json.gz`: 103,863 bytes, SHA-256 `2d0aa6162eb6fd72ef8cc4edc9ed744118e39213546cb61e2703085d53c51e89`
  - `wheat-field.low.trace.json.gz`: 125,819 bytes, SHA-256 `018a7ea5f5d0661289133f84e16ef2dcca7d20caa6056810ed025f2a1580209a`
  - `wheat-field.medium.trace.json.gz`: 192,009 bytes, SHA-256 `3ca164c92dab5122243c9e9e4671cc5530a5c0b05ec1799ea4a7ed06d017f828`
  - `wheat-field.high.trace.json.gz`: 263,090 bytes, SHA-256 `d267a07e76f962b17369513db7bc5201ab50b564d11693605e73272ed2596e6f`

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
- **Traced:** 2026-12-28 by `scripts/trace_art.py grande-jatte-study`, with the settings its `grande-jatte-study` entry holds and
  kento 0.8.0, at four levels of detail:
  - `grande-jatte-study.rough.trace.json.gz`: 106,652 bytes, SHA-256 `7b0958d27cc6017e14cc003003402a0e12fcd9d5d1489e4d10dffcefb05383d4`
  - `grande-jatte-study.low.trace.json.gz`: 127,339 bytes, SHA-256 `acf1c62dd8df25595763984e68d0ea77ae060da641b2b0fbdbc89570e3faf9a0`
  - `grande-jatte-study.medium.trace.json.gz`: 194,072 bytes, SHA-256 `dd68fbcf0dcb5630b772b24f0436829af936833dc12da2b426ea577bf4c5df2f`
  - `grande-jatte-study.high.trace.json.gz`: 276,223 bytes, SHA-256 `1f5328601a63048028c41114734acbb8c95a6fbe4b643f0d725968fb3d82d445`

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
- **Traced:** 2026-12-28 by `scripts/trace_art.py rhinoceros`, with the settings its `rhinoceros` entry holds and
  kento 0.8.0, at four levels of detail:
  - `rhinoceros.rough.trace.json.gz`: 83,650 bytes, SHA-256 `c1d6bbdc52944e8aae44a801f0e0d12daf222edeefec2ad917e1f0852b704b30`
  - `rhinoceros.low.trace.json.gz`: 128,538 bytes, SHA-256 `c5e006b00ccd25fec6e2f8ffa7e7b72bb90d00d5f7fc33d7eca3a4bf81ab2d30`
  - `rhinoceros.medium.trace.json.gz`: 198,844 bytes, SHA-256 `5bb05804a0d1afa9243853399692376b6586f81ee2ef77b8c2a192caa83008e1`
  - `rhinoceros.high.trace.json.gz`: 277,000 bytes, SHA-256 `63fbdd77cd040e9c48a0e38ca368681b81f1be7ba44d5ff18dd066e54905ce8e`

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
- **Traced:** 2026-12-28 by `scripts/trace_art.py madame-x`, with the settings its `madame-x` entry holds and
  kento 0.8.0, at four levels of detail:
  - `madame-x.rough.trace.json.gz`: 49,516 bytes, SHA-256 `c36a0e28fd5675ae0c5a12290ca27e04ceecb01f002440abdbeeb951f3e245c6`
  - `madame-x.low.trace.json.gz`: 74,930 bytes, SHA-256 `85c99043b6591b0c436cb5a99e0692d24616241dc5fa93ff1a3e9198dcc19ba0`
  - `madame-x.medium.trace.json.gz`: 115,317 bytes, SHA-256 `a8b523675e515be34b33ba578c69bc7d2973267a5e670dbdb16437f4c03c1404`
  - `madame-x.high.trace.json.gz`: 149,165 bytes, SHA-256 `d3906ecf3cca690ce9bd6a97550cfa6b92426f63fc4842a364a5d440d47d6aa4`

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
- **Traced:** 2026-12-28 by `scripts/trace_art.py sudden-shower`, with the settings its `sudden-shower` entry holds and
  kento 0.8.0, at four levels of detail:
  - `sudden-shower.rough.trace.json.gz`: 83,376 bytes, SHA-256 `a642b8dfe444cdc5e92b095a7ee1cafebef7ea5dc7c95830ff9c83f0e5b21888`
  - `sudden-shower.low.trace.json.gz`: 128,952 bytes, SHA-256 `7cdf708638bce57b7058cdc92aefc438153ea2ca1c19b0cc3bc304ff186d490e`
  - `sudden-shower.medium.trace.json.gz`: 198,707 bytes, SHA-256 `ffec7362285e1ec3a18caeb015e7b1439c96dc17987f2e9ed3d73577f25ef12f`
  - `sudden-shower.high.trace.json.gz`: 276,019 bytes, SHA-256 `af27ddd8008caf16bcc818356a94512f910f2d95be239d9c60648c456d2496e3`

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
- **Traced:** 2026-12-28 by `scripts/trace_art.py glittering-sea`, with the settings its `glittering-sea` entry
  holds and kento 0.8.0, at four levels of detail:
  - `glittering-sea.rough.trace.json.gz`: 42,352 bytes, SHA-256 `574e432d501457cb9ec89115795b11387aedc931af13eb946b663a5800ded525`
  - `glittering-sea.low.trace.json.gz`: 79,476 bytes, SHA-256 `553c23cc5cc25325aabe595806cd36cff1d48f8a9f8a9cc96ce27b7280c66eb1`
  - `glittering-sea.medium.trace.json.gz`: 142,334 bytes, SHA-256 `a675137bed5324d2531aa819cf47f65ba93b8a46b5d01cee564ae849438590ac`
  - `glittering-sea.high.trace.json.gz`: 190,359 bytes, SHA-256 `682b93a9ba27914e35699f3ec2f2f62d8e28b66fcccc399ea80841ed6c443acd`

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
- **Traced:** 2026-12-28 by `scripts/trace_art.py sailing-boats-evening`, with the settings its
  `sailing-boats-evening` entry holds and kento 0.8.0, at four levels of detail:
  - `sailing-boats-evening.rough.trace.json.gz`: 30,783 bytes, SHA-256 `e5da9ccf40e68d70d680397ccf4efbbbacb7128113aaf32ca680bb2ab034fc1c`
  - `sailing-boats-evening.low.trace.json.gz`: 57,709 bytes, SHA-256 `1deeacf3b757c82d4b5a4e4e8e4ce086c1fd9a1da6f5f9239d097274bea1b650`
  - `sailing-boats-evening.medium.trace.json.gz`: 94,195 bytes, SHA-256 `e11587ddb989c9c8f14169d9f72defe1ffd5073f2541876624bab184ad76d37b`
  - `sailing-boats-evening.high.trace.json.gz`: 118,166 bytes, SHA-256 `5ebf64b37f47265f411bd9aa39d4f77459196590a290b4b572d370888b21dfd5`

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
- **Traced:** 2026-12-28 by `scripts/trace_art.py sailing-boats-night`, with the settings its `sailing-boats-night`
  entry holds and kento 0.8.0, at four levels of detail:
  - `sailing-boats-night.rough.trace.json.gz`: 11,112 bytes, SHA-256 `38ea902daac9b2153587a671b9c30d07810a2b6473db9ec9a4d7a028022f67e7`
  - `sailing-boats-night.low.trace.json.gz`: 21,149 bytes, SHA-256 `3ab0e2be368e7c5160ff497234eb882cff73191a51f70e4b2359151e60cebf23`
  - `sailing-boats-night.medium.trace.json.gz`: 38,257 bytes, SHA-256 `9933ed2f7388d1de45727cf1e940b1d0492f4a1cc970c53604ac80393c5e9e4d`
  - `sailing-boats-night.high.trace.json.gz`: 52,242 bytes, SHA-256 `f7b7ced8f1bfc36609133b32fe8ac5f0e32a11b3728d73ab7479e70142ef850d`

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
- **Traced:** 2026-12-28 by `scripts/trace_art.py sailing-boats-mist`, with the settings its `sailing-boats-mist`
  entry holds and kento 0.8.0, at four levels of detail:
  - `sailing-boats-mist.rough.trace.json.gz`: 22,492 bytes, SHA-256 `443961c7057f108eb3a5449efdac3127c00d62e4fc59dff469821a0a55dc8041`
  - `sailing-boats-mist.low.trace.json.gz`: 56,198 bytes, SHA-256 `86417c80dd06f54dcd5deac14989057fa5bd91f4ee17e8d4aaf4b4c2d9eebabe`
  - `sailing-boats-mist.medium.trace.json.gz`: 108,414 bytes, SHA-256 `ab276a707a4e82cc37b4b73eba05178e9c72112e23bc2629a92b37f89eb68f66`
  - `sailing-boats-mist.high.trace.json.gz`: 140,732 bytes, SHA-256 `109bea2f98b6e93b772e1b40f58b7ebb606e570cec66d74f0fd6624791a392dc`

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
- **Traced:** 2026-12-28 by `scripts/trace_art.py taj-mahal-mist`, with the settings its `taj-mahal-mist` entry holds
  and kento 0.8.0, at four levels of detail:
  - `taj-mahal-mist.rough.trace.json.gz`: 50,701 bytes, SHA-256 `565f8965c29b41d11728712125f62d5ecc74218260ab1e7a74d5b93ee45f7380`
  - `taj-mahal-mist.low.trace.json.gz`: 82,065 bytes, SHA-256 `b0b0398272497514b730fc773dc3988ee4ad1a8b5a91d711d49da254bf3404a3`
  - `taj-mahal-mist.medium.trace.json.gz`: 128,394 bytes, SHA-256 `4069df0c3cf7089b2920aa3fc8aed5268a937b7fe3ff4e4da3db61bc2d0ccbaa`
  - `taj-mahal-mist.high.trace.json.gz`: 174,296 bytes, SHA-256 `c7905c2a2a7422dcb86dc1c7948ce178666f0d92a9a60598df5b6980cee19683`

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
- **Traced:** 2026-12-28 by `scripts/trace_art.py hirosaki-castle`, with the settings its `hirosaki-castle` entry
  holds and kento 0.8.0, at four levels of detail:
  - `hirosaki-castle.rough.trace.json.gz`: 80,092 bytes, SHA-256 `81dabbf5cb4f81c788b46925a39b883d11265aae132936a5bb3e204750092b72`
  - `hirosaki-castle.low.trace.json.gz`: 124,325 bytes, SHA-256 `c60340acc7dd597ab0541af01fb2b10b46c09be2159ed364bbee15a297d203bf`
  - `hirosaki-castle.medium.trace.json.gz`: 192,775 bytes, SHA-256 `7192f686e071793e6a545a5c487ba9e0372069c6b7838362e15d574740945bb1`
  - `hirosaki-castle.high.trace.json.gz`: 279,737 bytes, SHA-256 `e38f15ef81739e0f3f9ec004c14b00c2a17bfda4fc10d157126d180852524b71`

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
- **Traced:** 2026-12-28 by `scripts/trace_art.py yomei-gate`, with the settings its `yomei-gate` entry holds and
  kento 0.8.0, at four levels of detail:
  - `yomei-gate.rough.trace.json.gz`: 90,988 bytes, SHA-256 `73984c1aa3b466ba5dee1cf4c089fac92b23b51f7045cdd6d073614475ed35be`
  - `yomei-gate.low.trace.json.gz`: 126,751 bytes, SHA-256 `e5094f201b133c88a5660ca5d00bfa7acd89292c57f7d1d3f9b7a0b2098bf4f6`
  - `yomei-gate.medium.trace.json.gz`: 197,268 bytes, SHA-256 `80e578fd2af53a752a9aefca8d6d01f2d42c2e08e1d5a9410979fc719c02911f`
  - `yomei-gate.high.trace.json.gz`: 274,193 bytes, SHA-256 `d69c4daace41c3d37f166cb609fe88dfe0114e3469cf2e7adb4280916cc9c371`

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
- **Traced:** 2026-12-28 by `scripts/trace_art.py toshogu-shrine`, with the settings its `toshogu-shrine` entry
  holds and kento 0.8.0, at four levels of detail:
  - `toshogu-shrine.rough.trace.json.gz`: 79,867 bytes, SHA-256 `a917a5406cc5be3b8b6b2af11e62f768dc7d11a15fe054f86087ab9b16ebf42d`
  - `toshogu-shrine.low.trace.json.gz`: 129,464 bytes, SHA-256 `07ad34893eb8f4565de863b5517ef572712d16e6a8e6d57b86dd52c05bb15df9`
  - `toshogu-shrine.medium.trace.json.gz`: 198,799 bytes, SHA-256 `1b4bdb9dcc2dd6e007af1e96ce39567a872bf4fd1a19239207f76ba9e6dddc29`
  - `toshogu-shrine.high.trace.json.gz`: 276,076 bytes, SHA-256 `5b87be1fa49a16ec4b9865adce08e4713d106e6689e7460425e32522e852bff3`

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
- **Traced:** 2026-12-28 by `scripts/trace_art.py harvesters`, with the settings its `harvesters` entry holds and
  kento 0.8.0, at four levels of detail:
  - `harvesters.rough.trace.json.gz`: 102,984 bytes, SHA-256 `9c621d81423a8c8b0861401481fd6455e8ba8b905fe15fcfdfbf71551614b8b4`
  - `harvesters.low.trace.json.gz`: 127,029 bytes, SHA-256 `18d69395ea4adc2541f2de15638d3991ecee7c74d12d9d46a7e2e5bf8b7bb0fa`
  - `harvesters.medium.trace.json.gz`: 192,292 bytes, SHA-256 `7b27e202e006131dc930bae13e994003cb1f8d0513bf1223adba71ca092435ee`
  - `harvesters.high.trace.json.gz`: 271,946 bytes, SHA-256 `c9269fc9e48515210f93b01de7c38ac2e78ad3e0f0825510d169a62bba87bd2d`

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
- **Traced:** 2026-12-28 by `scripts/trace_art.py mada-primavesi`, with the settings its `mada-primavesi` entry holds and
  kento 0.8.0, at four levels of detail:
  - `mada-primavesi.rough.trace.json.gz`: 79,128 bytes, SHA-256 `868f1e3b7cdc6b6eee012e204db54290fb43d560e3571b9afbae27843ac03cab`
  - `mada-primavesi.low.trace.json.gz`: 129,722 bytes, SHA-256 `0b203a05a28b060c9c946ea5b0704a31aebfac112cfab7c33d8f24b18f02f816`
  - `mada-primavesi.medium.trace.json.gz`: 197,778 bytes, SHA-256 `9d46dffd8ae0acb896a9381b125e9b6dd176c2947f5d942852cae0b31b0f8ede`
  - `mada-primavesi.high.trace.json.gz`: 277,698 bytes, SHA-256 `05ebbab3ee4073af9dcb57e0be98f103061ad1ae019b2c4e339363f3fdd6bb0d`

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
- **Traced:** 2026-12-28 by `scripts/trace_art.py dance-class`, with the settings its `dance-class` entry holds and
  kento 0.8.0, at four levels of detail:
  - `dance-class.rough.trace.json.gz`: 100,796 bytes, SHA-256 `6f7bd42f7d04c5125384e913898740a99958413402f791254a4dac5f421e62c5`
  - `dance-class.low.trace.json.gz`: 118,923 bytes, SHA-256 `c66d3ea80d592fb7f531cd135fcfdbab093c005fe9200eb8f78455f77197fe83`
  - `dance-class.medium.trace.json.gz`: 186,812 bytes, SHA-256 `015cc3d97947bb6372e36ed36fc332d3a04665a8b87e07190b5c048088847acf`
  - `dance-class.high.trace.json.gz`: 263,132 bytes, SHA-256 `34e31553963f41012cc3e0d40f68ed5af6f6cf535acaca26c4d0aa68117769b3`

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
- **Traced:** 2026-12-28 by `scripts/trace_art.py soup-can --source <the file>`, with the settings its
  `soup-can` entry holds and kento 0.8.0, at four levels of detail:
  - `soup-can.rough.trace.json.gz`: 26,237 bytes, SHA-256 `3e41673562f72008ed510d13d70a4f6cce15dcf2835585cea8e843d8113eb191`
  - `soup-can.low.trace.json.gz`: 49,568 bytes, SHA-256 `54179bf9c1d10511bd868afca7fb42db844682049a551ab2de7f3b6f4da60b3e`
  - `soup-can.medium.trace.json.gz`: 86,179 bytes, SHA-256 `8e5661833a613369d50f79cdbb4c6735da20542fd322c128dd6f1e2e45069cda`
  - `soup-can.high.trace.json.gz`: 112,153 bytes, SHA-256 `8be96f2821175e07fa094834c5dcec1e36d8f344f4729aee9308f0af82a4343f`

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
- **Traced:** 2026-12-28 by `scripts/trace_art.py aneto-caldo --source <the file>`, with the settings its
  `aneto-caldo` entry holds and kento 0.8.0, at four levels of detail:
  - `aneto-caldo.rough.trace.json.gz`: 73,445 bytes, SHA-256 `06f052d2348681b1dcb799db231bcb60d0e627b6b4d0efde0354a84f67cf7f18`
  - `aneto-caldo.low.trace.json.gz`: 114,848 bytes, SHA-256 `2b887985be6545cdc1dd1a8df8705d49a6d4f925fd544398c07d8371d396a642`
  - `aneto-caldo.medium.trace.json.gz`: 168,564 bytes, SHA-256 `5b8629e2f11740c628b8c888556b86da7bf81ba1ecc97b25fb7868154766b1c9`
  - `aneto-caldo.high.trace.json.gz`: 207,092 bytes, SHA-256 `83ecc35529364a40ba5b3750bb821b828475af889493f05599e3139ccdb093aa`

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
- **Traced:** 2026-12-28 by `scripts/trace_art.py avecrem --source <the file>`, with the settings its
  `avecrem` entry holds and kento 0.8.0, at four levels of detail:
  - `avecrem.rough.trace.json.gz`: 35,459 bytes, SHA-256 `6beceb6cbd8bc7b6fbbea74f332d8a35ff2fdba7b03a19c912747cd31fe370a4`
  - `avecrem.low.trace.json.gz`: 62,706 bytes, SHA-256 `b2fab0407f72ff813a60d872f69490386f66887e0f8602afe3259e02fa71491f`
  - `avecrem.medium.trace.json.gz`: 90,398 bytes, SHA-256 `f44a2cad2dc19c450921276a4657a7386e39c4b6b021bce32414b2a59a7511ba`
  - `avecrem.high.trace.json.gz`: 108,941 bytes, SHA-256 `5d9395b5ac83d6a769b4c4d9c810ffe5f4f915c5b14eb386e61f2fd0b7ca4b1b`

  Thirteen layers, bottom up: twelve inks (`paper`, `steam`, `pale`, `yellow`, `crust`, `haze`, `sky`, `roast`,
  `band`, `sauce`, `navy`, `red`), each also covering the darker ones, and `line`. The flat areas trace cleanly;
  the casserole, a photograph, comes out as patches of brown, and its steam takes the crust's ink.
