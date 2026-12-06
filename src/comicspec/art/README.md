# Artwork scans

Public-domain artworks a strip quotes, embedded in its SVG as data URIs (see
[ADR 0001](../../../docs/design/0001-embedded-artwork-scans.md)). Every file here has an entry below naming its
source and licence; a test fails on a file without one.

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
