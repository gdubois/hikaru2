## Pass 102 (2026-12-06): gfx_canvas - font specimen, text placer and line rasterizer to preview a repaint before any byte moves

Directive 2 (the authoring + verification tool layer) was missing three primitives: a way to see a
whole font at a given scale (a specimen sheet), a way to typeset a word at screen coordinates on a
scratch canvas, and a line rasterizer for rules and underlines. `tools/shared/tools/gfx_canvas.py`
adds all three to the shared package, so a repaint can be previewed - and its ink counted - as an
image before any ROM byte moves. The canvas is the proof; the `patches/*.tsv` stages stay the
product. Nothing here opens a ROM.

## What landed

- `Canvas(w, h, fill=0)` - an indexed-pixel buffer (`px[y][x]`, 0 = background). `set(x, y, ink)`
  and `blit(grid, x, y, ink)` clip at the edges instead of raising, so an author can stamp near a
  border and see the cut; `blit` stamps only truthy cells, so a repaint blanks its box first (the
  blank-then-typeset order the live repainters already use). `save_png(path, pal)` writes a palette
  PNG through `gbagfx.write_pal_png` (stdlib only, no PIL).
- `line(x0, y0, x1, y1)` - Bresenham, both ends inclusive; every step 8-connected and monotone
  toward the far end. `draw_line(canvas, p0, p1, ink)` stamps the walker onto a canvas.
- `place_text(canvas, word, x, y, font, scale, ink)` - typeset a word at canvas coords, return its
  `(w, h)` extent.
- `font_sheet(font, scale, charset=None, path=None, cols=None, pad=2, pal=None, ink=1)` - lay a whole
  font out as a contact sheet (one cell per character, wrapped at `cols`, default `ceil(sqrt(n))`);
  returns the Canvas and writes a palette PNG when `path` is given.

## The decision worth pinning: place_text scales uniformly

`place_text` composes `plate_core.grid(word, scale, font)` - the house rasterizer (ink pixels, letter
advance, horizontal widening) - with a **vertical row repeat**, so `scale` grows a glyph in both axes:
`"AB"` at scale 2 is `22 x 14`. `plate_core.grid` alone is the **width-only** plate convention the
shipped banners paint (7 rows of 2x-wide cells, pinned by `test_grid_fit_falls_back_by_declared_style_order`
in `tests/test_plate_core.py`, pass 23 as shipped), so `place_text` deliberately does not reuse it
bare; it agrees with `font_sheet` (each glyph pixel a `scale x scale` block) and `plate_core.fit`'s
`gh*scale` height reservation instead. Drop the vertical repeat and `scale=2` ships stretched banner
text where a uniform glyph was meant.

## Tests

`tools/shared/tools/tests/test_gfx_canvas.py`, ten tests in the house style: line exactness
exhaustively over a dense square (`range(-4, 5)` on all four axes = 9^4 = 6,561 endpoint pairs -
exact endpoints, in-bounds, 8-connected, monotone), known line cases, `set` clipping, blit
transparency, uniform scale (the `22 x 14` pin + identical vertical row pairs), scale-1 ink
(`== _hashes(GLYPHS, "AB")`), edge clipping, `draw_line` stamps, the `font_sheet` PNG round-trip
(every `#` becomes `scale^2` ink, read back through `gbagfx.read_png`) and charset/cols honoring.
Shared suite: **120 passed, 1 skipped**.

## Commit chain

Submodule `tools/shared` committed + pushed to `origin/main` (`d8469da..76bb919`, SHA
`76bb9197c6fd8c97cbe6dbba08bd57c2270dbe0c`); the hikaru2 pointer is bumped to it and the pass-102
commit stays local, NOT pushed (the user's call). Build unchanged
`29358577e3d352ba27be965e95e9136bcb1e094c` - this pass moves no ROM bytes. Proof is programmatic (no
vision): a standalone `font_sheet` render reads back through `gbagfx.read_png` at the expected size
with every `#` counted as `scale^2` ink.

## Log

- 2026-12-06: `gfx_canvas.py` + `test_gfx_canvas.py` written; shared suite green (120 passed,
  1 skipped); standalone font-sheet PNG round-trip verified (`font_sheet(GLYPHS, 2)` -> 84x96,
  ink 2332 = 4 * 583).
- 2026-12-06: submodule committed + pushed (`d8469da..76bb919`); hikaru2 pointer bumped; docs
  (`docs/re/graphics.md`, `tools/README.md`, `docs/status.md`) updated; hikaru2 commit local,
  not pushed.