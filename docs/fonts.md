# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| tools/fonts/DotGothic16-Regular.ttf | https://fonts.google.com/specimen/DotGothic16 | OFL 1.1 | yes, as rendered glyphs | `tools/gfx_labelbands.py` drawn labels (options, records) | none |

The `.ttf` itself is an **untracked local input** (gitignored with `tools/fonts/` since 2026-11-25;
sha1 and re-fetch note in `docs/re/upstream.md`). Only rendered glyphs ship in the patch, so the file
never needs to be in the repo or the release zip.
