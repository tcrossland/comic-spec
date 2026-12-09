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
  The original isn't kept here.
- **Licence:** Public Domain, as for `great-wave.jpg`.
- **Traced:** 2026-12-06 by `scripts/trace_art.py great-wave`, with the settings its `great-wave` entry holds and
  ImageMagick 7.1.2-36, at four levels of detail:
  - `great-wave.rough.trace.json.gz`: 68,394 bytes, SHA-256 `165b09a089edb242a2eebd5eeab100010a7a302f62a70afc932751ab0c400521`
  - `great-wave.low.trace.json.gz`: 126,578 bytes, SHA-256 `fea0b497de27014b5dd234cd483fc7d080f6281f2ffe65d93f8833ca93f3432f`
  - `great-wave.medium.trace.json.gz`: 199,679 bytes, SHA-256 `225cc9e05bf234f4e3f04970c861848bd32c6354b7f5e9e97d27ea119078bf2e`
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
- **Traced:** 2026-12-08 by `scripts/trace_art.py mona-lisa`, with the settings its `mona-lisa` entry holds and
  ImageMagick 7.1.2-36, at four levels of detail:
  - `mona-lisa.rough.trace.json.gz`: 109,895 bytes, SHA-256 `f8fdc8b3eca4d831ef6769705acbd322c2a5728a1b4cb6c3941df4562074b375`
  - `mona-lisa.low.trace.json.gz`: 129,089 bytes, SHA-256 `928c854aca64978f329cfe4de544f908cae5a606cf2e85af59db668a8f216009`
  - `mona-lisa.medium.trace.json.gz`: 198,757 bytes, SHA-256 `8e5f6c86e839675b765ef3a669b4f193991614784b91fa00caca4d04bf3c897c`
  - `mona-lisa.high.trace.json.gz`: 279,749 bytes, SHA-256 `82e31a89582113bf73684037b92d0cca8866d5d27fc8409852c637295059bba3`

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
  - `pop-mona.rough.trace.json.gz`: 94,221 bytes, SHA-256 `eb4d3e16e7c40ee4b64e109fd88dff0f63113048c51f241662cd34bb93dc5747`
  - `pop-mona.low.trace.json.gz`: 129,893 bytes, SHA-256 `4af68cd37911d44ab213923572082976013ed34b39f7de198e12d1882cb9752b`
  - `pop-mona.medium.trace.json.gz`: 199,164 bytes, SHA-256 `f683db615eef659970d2e0e4d9e22ae85cb580be23ce9cbd5e1ba43b7fa17cc7`
  - `pop-mona.high.trace.json.gz`: 276,321 bytes, SHA-256 `d33240f46c172afa0cd6859eb97b8b3a2822a25c4bc4376ac985c270f16df44d`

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
- **Traced:** 2026-12-08 by `scripts/trace_art.py takiyasha-left`, with the settings its `takiyasha-left` entry
  holds and ImageMagick 7.1.2-36, at four levels of detail:
  - `takiyasha-left.rough.trace.json.gz`: 87,462 bytes, SHA-256 `4841f41ae60c9953712a42ffe5fe7177ec00f0c9621851b5f85d6ae97938e80f`
  - `takiyasha-left.low.trace.json.gz`: 129,375 bytes, SHA-256 `0419b71df1cab423b39263aef7c0022749f3bb23e1c8a9855832cf82b4fbe72c`
  - `takiyasha-left.medium.trace.json.gz`: 198,871 bytes, SHA-256 `73a625fd24c3255e80502790e96076e4a5a73029ce7a478de0e45bfad2a4bb5c`
  - `takiyasha-left.high.trace.json.gz`: 329,138 bytes, SHA-256 `8d8bca456705d3706fb4b743f61a9a69e888832f9c62bf6cec6b8172c3ca854d`

  Sixteen inks and `line`, the key block; the right sheet has fourteen. The inks are laid in an order chosen to
  redraw few edges, not from light to dark, and each layer covers every later one. A layer is empty where its
  ink has no patch big enough for that level: `sky` in this sheet's `rough`. These traces are larger than the
  others here: up to 450 KB, against 300 KB. Layers, bottom up: `paper`, `red`, `bone`, `peach`, `straw`, `gold`, `rust`, `shade`, `mist`, `ash`, `grey`, `black`, `dusk`, `blue`, `deep`, `sky`, `line`.

## takiyasha-centre.*.trace.json.gz

- **Work:** the centre sheet of Kuniyoshi's triptych, the skull over Mitsukuni and his retainer; see
  `takiyasha-left.*.trace.json.gz` above.
- **Source:** the same object and the same file as `takiyasha-left.*.trace.json.gz`, above.
- **Licence:** CC0 1.0, as for `takiyasha-left.*.trace.json.gz`.
- **Traced:** 2026-12-08 by `scripts/trace_art.py takiyasha-centre`, with the settings its `takiyasha-centre`
  entry holds and ImageMagick 7.1.2-36, at four levels of detail:
  - `takiyasha-centre.rough.trace.json.gz`: 86,792 bytes, SHA-256 `208efddbf736d6aa290dba48e8949923c4027784c64e14016a9c518f125bb682`
  - `takiyasha-centre.low.trace.json.gz`: 129,889 bytes, SHA-256 `1215f0a669ca0909ee71b092ea1e1b0a01d59c3e77ba86e06e19d823dff6cb85`
  - `takiyasha-centre.medium.trace.json.gz`: 198,491 bytes, SHA-256 `808772c810c0e9ee6a7829b5450da6199f75597d06e2c4bd42fc593263641526`
  - `takiyasha-centre.high.trace.json.gz`: 277,862 bytes, SHA-256 `e6343df36cd67dcd5541c1d69ff3b1ae9aa48f788ffb4be3bebea9bc4e9eaa23`

  Layers, bottom up: `sky`, `peach`, `straw`, `paper`, `bone`, `mist`, `gold`, `shade`, `ash`, `grey`, `dusk`, `black`, `rust`, `red`, `blue`, `deep`, `line`.

## takiyasha-right.*.trace.json.gz

- **Work:** the right sheet of Kuniyoshi's triptych, the spectre's ribcage; see `takiyasha-left.*.trace.json.gz`
  above.
- **Source:** the same object and the same file as `takiyasha-left.*.trace.json.gz`, above.
- **Licence:** CC0 1.0, as for `takiyasha-left.*.trace.json.gz`.
- **Traced:** 2026-12-07 by `scripts/trace_art.py takiyasha-right`, with the settings its `takiyasha-right` entry
  holds and ImageMagick 7.1.2-36, at four levels of detail:
  - `takiyasha-right.rough.trace.json.gz`: 73,903 bytes, SHA-256 `5f1a690c1d505d4887ad2ce2e06104f01bd6cb1be713e43ad65a8b04a7beb521`
  - `takiyasha-right.low.trace.json.gz`: 125,282 bytes, SHA-256 `d423b01196ffe69a279452ad6f694795c7f200169ef34593648bc304d746aa68`
  - `takiyasha-right.medium.trace.json.gz`: 196,973 bytes, SHA-256 `9c875262fa314d86548d70544c2518abcfb67e3bf46c741b09c21cbba9a6a230`
  - `takiyasha-right.high.trace.json.gz`: 276,267 bytes, SHA-256 `a10dec30a8169e6a4f85d6470fa7d2dee2d33445a1933bb5b69bf7428a2092e5`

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
  - `red-fuji.rough.trace.json.gz`: 61,428 bytes, SHA-256 `5ae04949d4125f607add8396e5f26dd95ef0706955bcb031e1e7d9eb3d07dc76`
  - `red-fuji.low.trace.json.gz`: 102,900 bytes, SHA-256 `c5199790b7f969b9ee7982d38747e632b7ff921d6dae0ea397cb9f920e76b8eb`
  - `red-fuji.medium.trace.json.gz`: 151,163 bytes, SHA-256 `786bbf54c43c7801df4384993f2930f28c55f0ab81d8319a4155459b36e9ce87`
  - `red-fuji.high.trace.json.gz`: 198,467 bytes, SHA-256 `9c0befbdce30c1313bf66e0f4d69238a4dcbd21f1acf7f9924c9a65238db7c60`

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
- **Traced:** 2026-12-08 by `scripts/trace_art.py young-woman`, with the settings its `young-woman` entry holds and
  ImageMagick 7.1.2-36, at four levels of detail:
  - `young-woman.rough.trace.json.gz`: 36,115 bytes, SHA-256 `8baf2f346e1182a426f6b64d9bf2eefad059e1194664941defc6ec6c8a97ad29`
  - `young-woman.low.trace.json.gz`: 54,010 bytes, SHA-256 `2f45b808b34925d03807ca9f86450673e2a3ec065380ef3cca9d4df7248f0ede`
  - `young-woman.medium.trace.json.gz`: 81,881 bytes, SHA-256 `b6e37e5b258c6779cb6821f51a35b9b222a89b4759b4260e3e54e7657909bdfc`
  - `young-woman.high.trace.json.gz`: 110,922 bytes, SHA-256 `78a5d0fac4ef416321f38fa77fa789f4a7dcd9eceb5f104d68c57d55b7d22e23`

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
  - `wheat-field.rough.trace.json.gz`: 107,551 bytes, SHA-256 `c5d56556f0937a81b981188314b04516ad879ff34fc8b76e2d9e1ff835484cfb`
  - `wheat-field.low.trace.json.gz`: 129,218 bytes, SHA-256 `8769ceb14ed58d3b62fe049ab3110d400cce06d3579e3695906575dbb30881c5`
  - `wheat-field.medium.trace.json.gz`: 197,963 bytes, SHA-256 `937cb5556158a6d0b737d20eeac1535ac1d6b0995ec7ebfb6a52ff5cfaf59e07`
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
  - `grande-jatte-study.rough.trace.json.gz`: 108,848 bytes, SHA-256 `ed570142a16d75e37589bd75d08111d4174bc2eb8fdc497400bd0cd6dd52a9fb`
  - `grande-jatte-study.low.trace.json.gz`: 129,514 bytes, SHA-256 `a590a0f7f1b9de2f8c0cdf105448a8383284d6901de7b2e8d56ae51409d4c660`
  - `grande-jatte-study.medium.trace.json.gz`: 197,807 bytes, SHA-256 `59dd182f6cd4b794963ea873042290c821372874fd14489aeb6e404cfc3817c5`
  - `grande-jatte-study.high.trace.json.gz`: 279,143 bytes, SHA-256 `cdb68c0bfee65ac21548d35eb89084e478c4e3f108426b81de8107b169281dbc`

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
- **Traced:** 2026-12-08 by `scripts/trace_art.py rhinoceros`, with the settings its `rhinoceros` entry holds and
  ImageMagick 7.1.2-36, at four levels of detail:
  - `rhinoceros.rough.trace.json.gz`: 83,719 bytes, SHA-256 `07ee5bcfb31a2feec695af804791cc9ea78b63ca306d511648a33471c804fc74`
  - `rhinoceros.low.trace.json.gz`: 128,364 bytes, SHA-256 `0beb6fc2356acbcbdf1d784e8e3bc19cf5fa7273aabe246da7f4f81c2b732c0d`
  - `rhinoceros.medium.trace.json.gz`: 199,053 bytes, SHA-256 `88feb26d1bd08cc703956c11ec4ebf16a84f3e96e9aee1c985bda3a3792bce54`
  - `rhinoceros.high.trace.json.gz`: 277,229 bytes, SHA-256 `c7d28bcef20d5f5bd32bfdb3d683a2a97445c3bd69f9e070cf1e9f89d5e8bfce`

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
- **Traced:** 2026-12-08 by `scripts/trace_art.py madame-x`, with the settings its `madame-x` entry holds and
  ImageMagick 7.1.2-36, at four levels of detail:
  - `madame-x.rough.trace.json.gz`: 50,494 bytes, SHA-256 `9aeb7c60159e447ebffe4d6903e91b68a3d082f40b6c0648566832825b84f16e`
  - `madame-x.low.trace.json.gz`: 73,248 bytes, SHA-256 `7c7f3e93ca28bc1ad7ecfbe45bfb0fd1f767e1b015f252ea25d64eb2bc74734d`
  - `madame-x.medium.trace.json.gz`: 113,702 bytes, SHA-256 `de339118b98aefb53cd6c6a0e501ac5c6510d475fbc382c0280039dfb0baacd8`
  - `madame-x.high.trace.json.gz`: 146,212 bytes, SHA-256 `7f37bcc428e194dca8d2affece2625c3bd517e50012328849a4ced950160b0a3`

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
  - `sudden-shower.rough.trace.json.gz`: 87,480 bytes, SHA-256 `7a950dbec2dfc55b207aa950b568e681eb73c844715744991cae702ade256b28`
  - `sudden-shower.low.trace.json.gz`: 128,838 bytes, SHA-256 `b206767514ba4f6d7e9d5e9035bbf1f2c53ef7cd3d0dceb95cb220c3b01bbb65`
  - `sudden-shower.medium.trace.json.gz`: 198,161 bytes, SHA-256 `489368f396302bdd2ade3f23fa8e31ae9430659d2fbb4ead1109a4b85b01835e`
  - `sudden-shower.high.trace.json.gz`: 278,895 bytes, SHA-256 `1ea655d6541f71faf0a93368444c89db086ec99b18b376f9222a686a3ae3364b`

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
- **Traced:** 2026-12-09 by `scripts/trace_art.py glittering-sea`, with the settings its `glittering-sea` entry
  holds and ImageMagick 7.1.2-36, at four levels of detail:
  - `glittering-sea.rough.trace.json.gz`: 41,772 bytes, SHA-256 `f4cd210b6698b6b598e7c993a24ffec5634de002f0188c68e45f3e29dd8d7ea2`
  - `glittering-sea.low.trace.json.gz`: 78,269 bytes, SHA-256 `0b47cd39942b7b7f4c38e06adfe16969e8dbda273d93bff935bdb44b1ecae90d`
  - `glittering-sea.medium.trace.json.gz`: 140,080 bytes, SHA-256 `8fc21d6e8eec60be78c4021b6f6993558ce1d0c75d832bb65cacf2562fb2f463`
  - `glittering-sea.high.trace.json.gz`: 187,726 bytes, SHA-256 `f959a499d959e112c175281a5069c7e97e234b45f225bf6906c599464cfc3686`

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
- **Traced:** 2026-12-09 by `scripts/trace_art.py sailing-boats-evening`, with the settings its
  `sailing-boats-evening` entry holds and ImageMagick 7.1.2-36, at four levels of detail:
  - `sailing-boats-evening.rough.trace.json.gz`: 30,078 bytes, SHA-256 `aa2d14a692949e895ca739ba5392582dd8a0794057e909f1cce1d4fef297354a`
  - `sailing-boats-evening.low.trace.json.gz`: 57,151 bytes, SHA-256 `270b757e56b7f6e53e8f54c14d0ea4280123231f2141d22cfbf15b186b059528`
  - `sailing-boats-evening.medium.trace.json.gz`: 92,978 bytes, SHA-256 `87ce0e8b2acc865bd3f9131d48460949afaa316ec61f87c73047113638751109`
  - `sailing-boats-evening.high.trace.json.gz`: 115,731 bytes, SHA-256 `3b5acaa4bb71049475a989acc1f21783e7bb81893223087d80c709c64afe9f3c`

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
- **Traced:** 2026-12-09 by `scripts/trace_art.py sailing-boats-night`, with the settings its `sailing-boats-night`
  entry holds and ImageMagick 7.1.2-36, at four levels of detail:
  - `sailing-boats-night.rough.trace.json.gz`: 10,978 bytes, SHA-256 `8bfbc017223faa8f15266ad4d69506967e049c88a3d1128bff3e492cbf650163`
  - `sailing-boats-night.low.trace.json.gz`: 21,321 bytes, SHA-256 `bc02a72d2b64b00860e2296bc571b0946bbcb9de60350533cdaaad75fdc48453`
  - `sailing-boats-night.medium.trace.json.gz`: 38,713 bytes, SHA-256 `f193905fb718b3c6976533666e12fc8ff9f46ebd1bc1f8df53ffc359de99d12e`
  - `sailing-boats-night.high.trace.json.gz`: 53,104 bytes, SHA-256 `49295dc327c979833b1ab103ec8aa474d19bf99d68abeb3df205eac7a94c4cfd`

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
- **Traced:** 2026-12-09 by `scripts/trace_art.py sailing-boats-mist`, with the settings its `sailing-boats-mist`
  entry holds and ImageMagick 7.1.2-36, at four levels of detail:
  - `sailing-boats-mist.rough.trace.json.gz`: 23,252 bytes, SHA-256 `e1bbc51e05f95a7cac41722a8d1b7e4d72fc4b0ec57f81d3066c58b8a2ae707c`
  - `sailing-boats-mist.low.trace.json.gz`: 56,789 bytes, SHA-256 `2fdb12da40e1ad69a6c1159a1d1a2f5c0960ccf98a419290310bae4df70e8fdb`
  - `sailing-boats-mist.medium.trace.json.gz`: 110,538 bytes, SHA-256 `ceb948f7ad3cb46f07deffe70a6873757df6368ca2e53b8f456aa31d4c38450e`
  - `sailing-boats-mist.high.trace.json.gz`: 142,566 bytes, SHA-256 `42122b3379f0aa69a8227ba3ec47887d0bb373e754503786789b06fa1cf4d069`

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
- **Traced:** 2026-12-09 by `scripts/trace_art.py taj-mahal-mist`, with the settings its `taj-mahal-mist` entry holds
  and ImageMagick 7.1.2-36, at four levels of detail:
  - `taj-mahal-mist.rough.trace.json.gz`: 50,409 bytes, SHA-256 `76154d5275fe3b402093141784977826372ef83be9ab4685112f5065f4ec9d82`
  - `taj-mahal-mist.low.trace.json.gz`: 80,328 bytes, SHA-256 `99b46b894dd37b4001f7231e21b4d21b0ce40618ca0e542aa16ba6062c0d544b`
  - `taj-mahal-mist.medium.trace.json.gz`: 126,629 bytes, SHA-256 `c0e87d7f6a95d9fbb67e718a56fa132d3eb5215fe1d8af82521e0e1a0125cfe7`
  - `taj-mahal-mist.high.trace.json.gz`: 173,735 bytes, SHA-256 `c236ee84fbbdf891f0964f581b1866feaf901e8718037960731a8b19ba5b5d26`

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
- **Traced:** 2026-12-09 by `scripts/trace_art.py hirosaki-castle`, with the settings its `hirosaki-castle` entry
  holds and ImageMagick 7.1.2-36, at four levels of detail:
  - `hirosaki-castle.rough.trace.json.gz`: 80,828 bytes, SHA-256 `3d1cb21e922c1716c8d0a2f24e675221ed101cf87515068b18bd5793760d8adc`
  - `hirosaki-castle.low.trace.json.gz`: 125,507 bytes, SHA-256 `26c662f853112d9c9400788b899b2b772a88992512fd757e7bbb816449012947`
  - `hirosaki-castle.medium.trace.json.gz`: 193,550 bytes, SHA-256 `5609f4e14a0228343f24bc68e2cb0e85601175532d4c7a322bf0b9a45b1d151c`
  - `hirosaki-castle.high.trace.json.gz`: 277,869 bytes, SHA-256 `d535cafd8dcc62ada79b8fc001e5b7ac46465eea3f68466af4069a404f591c47`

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
- **Traced:** 2026-12-09 by `scripts/trace_art.py yomei-gate`, with the settings its `yomei-gate` entry holds and
  ImageMagick 7.1.2-36, at four levels of detail:
  - `yomei-gate.rough.trace.json.gz`: 93,668 bytes, SHA-256 `03a5451a9c4affc1a17c5413daf373aa81f42bce9aba164fb72b72a75638e2b9`
  - `yomei-gate.low.trace.json.gz`: 129,589 bytes, SHA-256 `43f63a3838539a70e981bcb10816bf9e2c64ba664f9bf6821f955612ebdd19e1`
  - `yomei-gate.medium.trace.json.gz`: 198,678 bytes, SHA-256 `9e97a8c849b4c10495a06c25adc33071edf4a8c2ec561420006e3d544661eda9`
  - `yomei-gate.high.trace.json.gz`: 276,284 bytes, SHA-256 `7710badc89aed8c2619c202970163208955e4f0480b8c08d9898a393abc9aa0a`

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
- **Traced:** 2026-12-09 by `scripts/trace_art.py toshogu-shrine`, with the settings its `toshogu-shrine` entry
  holds and ImageMagick 7.1.2-36, at four levels of detail:
  - `toshogu-shrine.rough.trace.json.gz`: 79,253 bytes, SHA-256 `d73c5bab683b56124871a2c27b2f62fa14926d36087b5233dae3dd21ec667b34`
  - `toshogu-shrine.low.trace.json.gz`: 128,915 bytes, SHA-256 `a85c8a02936bb5c91a63169474a5f0e21d4a5c16dbffddeccb0e1391eb65c8df`
  - `toshogu-shrine.medium.trace.json.gz`: 197,264 bytes, SHA-256 `9a09f0147151913caa78859f933844b77af923454b39279d799c10b16c08e1e9`
  - `toshogu-shrine.high.trace.json.gz`: 276,620 bytes, SHA-256 `17bc21e5967c57a9c81703f52944f0e7baaff790bfd5933bc49bd0650a4817ea`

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
- **Traced:** 2026-12-08 by `scripts/trace_art.py harvesters`, with the settings its `harvesters` entry holds and
  ImageMagick 7.1.2-36, at four levels of detail:
  - `harvesters.rough.trace.json.gz`: 107,831 bytes, SHA-256 `23848c7d9aefb8dfea0b24e1efb9838ba59fcb5d643ded54dcd293161022f01a`
  - `harvesters.low.trace.json.gz`: 129,822 bytes, SHA-256 `5d3ba287806cf9db06ae232024201b022d1a191ff5fd0451a6cac7ac63445f1f`
  - `harvesters.medium.trace.json.gz`: 199,467 bytes, SHA-256 `8143881cc014a0770aafd51d06a193aa6c7ee9a67a72152732ef490e2b84a4e3`
  - `harvesters.high.trace.json.gz`: 277,102 bytes, SHA-256 `0606583ab14527d17aa805371964c3f213af1d43d64b825dc41d7d4d2b1b0608`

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
- **Traced:** 2026-12-08 by `scripts/trace_art.py mada-primavesi`, with the settings its `mada-primavesi` entry holds and
  ImageMagick 7.1.2-36, at four levels of detail:
  - `mada-primavesi.rough.trace.json.gz`: 81,507 bytes, SHA-256 `8615288e02b15c3ae8bd6884fb0883162c787ac35600d1ccf0bfc28f259869e1`
  - `mada-primavesi.low.trace.json.gz`: 129,744 bytes, SHA-256 `8c8edd0ea57da9959791dea3c2677846284bbe61336678b66b67723edd0205dc`
  - `mada-primavesi.medium.trace.json.gz`: 199,801 bytes, SHA-256 `065a479e1ec3e2d9a53b307a7fe84cba2464ea5609860466e1a2b767245166c2`
  - `mada-primavesi.high.trace.json.gz`: 278,215 bytes, SHA-256 `6ba557bdae3a8e7e2c66b7c6c5dd55e36aed35efb6b2994f4dd21c042ea6d4ae`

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
  - `dance-class.rough.trace.json.gz`: 109,812 bytes, SHA-256 `c4a93bc5fb2f3c4f37d66f66485a812719ead7812fe1f5730ad755f168828cfc`
  - `dance-class.low.trace.json.gz`: 128,900 bytes, SHA-256 `4d8a405059a070b05f0abfcfe7282bdc68c75b368968a6711f6e948bdd197aa3`
  - `dance-class.medium.trace.json.gz`: 199,331 bytes, SHA-256 `e719f6f96ec86e8e97edaa57258e80dd25477f8f74e0896eb0b87d11e629856d`
  - `dance-class.high.trace.json.gz`: 277,268 bytes, SHA-256 `5eafebe46fbe758ef77c0dc081d9504f4e48802bdd0a88184e1c18ef40321ca2`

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
- **Traced:** 2026-12-08 by `scripts/trace_art.py soup-can --source <the file>`, with the settings its
  `soup-can` entry holds and ImageMagick 7.1.2-36, at four levels of detail:
  - `soup-can.rough.trace.json.gz`: 23,808 bytes, SHA-256 `1d34757072bd98f46699dfb906a3ef7e1f0f3c89a5caffc082c3a3bf8e827c0f`
  - `soup-can.low.trace.json.gz`: 43,872 bytes, SHA-256 `1108997e038c1ba23b074b47d73dd0989e1ba0eb5baf769e2c96a8394a2b14ab`
  - `soup-can.medium.trace.json.gz`: 75,384 bytes, SHA-256 `c770b83ef214b2d112454a690d4b0a0d24a414ca5057d30eb51e3e2b2ed57aef`
  - `soup-can.high.trace.json.gz`: 96,095 bytes, SHA-256 `dc5d7db2e112727d8059efc01ae1ae5eaf959aaffd2c353bce78566d7f0ccb0f`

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
- **Traced:** 2026-12-08 by `scripts/trace_art.py aneto-caldo --source <the file>`, with the settings its
  `aneto-caldo` entry holds and ImageMagick 7.1.2-36, at four levels of detail:
  - `aneto-caldo.rough.trace.json.gz`: 72,682 bytes, SHA-256 `6e9e81441ad4527916b2c3094743c78196a26f84224f0f9ff471aaf8e9afcf63`
  - `aneto-caldo.low.trace.json.gz`: 114,015 bytes, SHA-256 `da8182efd50bf41674c31be9dd3a6b1ea86e8152e3dbb3ffd687089939cf3b55`
  - `aneto-caldo.medium.trace.json.gz`: 165,305 bytes, SHA-256 `22f9131b62cb22675087e17795832f8cd79186525f5584a8463f9a181fb5cc45`
  - `aneto-caldo.high.trace.json.gz`: 202,461 bytes, SHA-256 `6ce7d0e6f57f6fb1adc5006176887c76a3faacda199eac12f7eefda4079ce695`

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
- **Traced:** 2026-12-08 by `scripts/trace_art.py avecrem --source <the file>`, with the settings its
  `avecrem` entry holds and ImageMagick 7.1.2-36, at four levels of detail:
  - `avecrem.rough.trace.json.gz`: 33,648 bytes, SHA-256 `efce74ac855a6064ed472c3c8e5f9298dbf3dd66971cd1634ec942bc3eba336e`
  - `avecrem.low.trace.json.gz`: 62,116 bytes, SHA-256 `4cb6e0d08cb285af31811cf7ac32baf99f249485e0997a89768d8a19aecb4266`
  - `avecrem.medium.trace.json.gz`: 88,911 bytes, SHA-256 `df70f9929b38c93dfd3362a3ae03aa271621de568ec64c42fbf14fa74cf2d9d6`
  - `avecrem.high.trace.json.gz`: 108,269 bytes, SHA-256 `a66518920b606a935bc4d8b654500accba7dcf7d9e9294992f37e4c7288ae5bf`

  Thirteen layers, bottom up: twelve inks (`paper`, `steam`, `pale`, `yellow`, `crust`, `haze`, `sky`, `roast`,
  `band`, `sauce`, `navy`, `red`), each also covering the darker ones, and `line`. The flat areas trace cleanly;
  the casserole, a photograph, comes out as patches of brown, and its steam takes the crust's ink.
