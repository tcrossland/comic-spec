# Values read from a spec

A spec is YAML, so any key can arrive as a number, a string, a bool, `null`, `.nan` or `.inf`, whatever its default suggests. Check each new key a background, prop, figure or panel takes:

- A number is refused, with an error naming the item and the key, if it is a bool, not an `int` or `float`, `nan` or `inf`. A `<= 0` or range check alone lets `.nan` through (`nan <= 0` is False) and often `.inf`.
- Test for a finite number by comparing with the largest float (`abs(v) <= sys.float_info.max`), not with `math.isfinite`, which raises `OverflowError` on an integer such as `10**400`. A size the renderer lays out or loops over (lettering, a balloon's width) also has an upper bound: far past it the render hangs.
- A text value goes through `str()`, after deciding what `null` means: `str(None)` draws the word "None".
- A value that looks like a time or a ratio (`3:45`) is read by YAML as a number unless quoted; say so in the error and in `docs/spec-format.md`.
- Tests probe each new key with `.nan`, `.inf`, `true`, `null` and a string.
