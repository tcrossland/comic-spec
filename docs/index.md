# comicspec

Comic strips written as text. A YAML file (the **spec**) describes the page layout, a cast of posable figures, a camera for each panel, and the lettering; `comicspec render` turns it into an SVG or HTML page, or a PNG. Every line is vector geometry drawn from the spec, with no image generation (a strip may quote a public-domain artwork as an embedded scan), so a strip can be edited, diffed and reviewed like code.

[![Detrás de cámaras, a four-panel strip in black-and-white manga style with screentone: two characters learn they can rotate, and when one turns side-on it is revealed as a flat cardboard cut-out on a stand.](gallery/detras/detras.png)](gallery/detras/index.md)

## Where to start

- [Gallery](gallery/index.md): every example strip, each with a link to its spec.
- [Cast](cast/index.md): the shared characters a strip can pull in with `from:`.
- [Spec format](spec-format.md): every key in a spec.
- [Lettering](lettering.md): the lettering rules, and which ones the renderer enforces.
- [Roadmap](roadmap.md): strips still to make.

To install comicspec and render a strip, follow [Install and render](https://github.com/tcrossland/comic-spec#install-and-render) in the README.
