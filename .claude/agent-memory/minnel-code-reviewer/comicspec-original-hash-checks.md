---
name: comicspec-original-hash-checks
description: "trace_art.py original hashes: verifying an added sha256 (djpeg, JPEG metadata, --check per file), probing --refused, mutation gaps"
metadata:
  type: project
---

Split from [[comicspec-trace-check-checks]] on 2026-12-28 (feat/refused-originals). Re-check the code's shape before trusting a detail.

**Refused originals (2026-12-28).** `--refused` keeps only a 200 reply that fails the hash: serve 403 and a short Content-Length from a local server too (both were raw tracebacks, nothing kept, follow-up steps re-run; the guide now says so for an HTTP status). Probe by copying one entry to a scratch `--artworks` file with a localhost url. The workflow skips follow-ups on `steps.refused.outputs.artifact-id`; upload-artifact sets it only when it uploaded (read its `src/upload/upload-artifact.ts` at the pinned SHA with `gh api`). No actionlint here. `def __reduce__` occurs twice in the script, so mutate by the return line.

**A hash added to an entry's `sha256` list (2026-12-28).** All cheap, so verify rather than cite:

- the old file is in `private/art/originals/<first 16 of its hash>.jpg`; the new one is in the run's `refused-<name>` artifact (`gh run download <id> --name refused-<name>` into an empty scratch folder);
- `djpeg -dct int -ppm` both and compare hashes;
- djpeg ignores EXIF orientation and ICC profiles, so list the JPEG's APP markers: orientation 1, and a profile that is sRGB;
- `trace_art.py <name> --source <file> --check` for each file (six runs took about a minute).

All held for great-wave, grande-jatte-study and madame-x. Naming `source()`'s plain-name copy for `art.sha256[0]` is caught since the commit after 6d6f4ff.
