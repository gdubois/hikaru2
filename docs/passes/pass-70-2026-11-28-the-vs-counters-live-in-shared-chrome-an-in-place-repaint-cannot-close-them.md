## Pass 70 (2026-11-28): the VS counters live in shared chrome - an in-place repaint cannot close them

### Scope
The pass-59 debt: the `0 勝` / `0 分` board counters (freeplay rules board, `freeplay_game`
f1900/f2350) and the rankrec rows. Subagent ticket asked for a blob-map paint; the sweep says
no such blob exists.

### The map (fill-attribution, `tools/gfx_windowattrib.py` - new, committed)
Fill a ROM range, replay the route, watch which VRAM tiles and which screen px move - the
counter-row art is runtime-transcoded, so `screenprobe` sees it as `runtime` and only a
ROM-side fill pins it. `--step 0x20` = one planar tile, `--step 1 --val 0x33` = one pixel.
- Left `勝` box: right 8 px = OBJ sprites `0x841180/0x8411A0/0x8411C0` (ROM 0x841198 group,
  obj#5 at (75,77), px x75-82 y77-92) drawn ON TOP; left part = BG ranges `0x841720` /
  `0x841740` / `0x841820` / `0x841840` - every one of them also paints box chrome (their
  bboxes run from x 11), i.e. SHARED tiles. Right box: same art at +0x900.
- Middle `分`: ink x131-139 y76-88 sits inside pill-chrome tiles `0x842420`/`0x8424A0`
  (16-px, two cells each - shared); OBJ `0x8423A0/0x8423C0` (obj#11) paints x148-155, a
  separate shape right of the glyph.
- Digits: `0` at `0x80CC00` (boxes) and `0x80AD00` (pill) - untouched by all of it.
- rankrec f2450 needs nothing: those rows are engine text (W/D/L), 0 px.

### Why no stage shipped
An OBJ-only paint (tried: 326 px, bbox (75,77)-(228,92)) erased the kanji's right third
instead of replacing the label - the glyph is a BG+OBJ composite on shared tiles. Meeting
"no kanji, nothing else moves" needs the tile-CLONE route (clone the chrome tiles to free
VRAM, rewrite the map cells - an engine/code stage, the pass-61 `atlas_clone` cost sheet), or
draw the labels by code. A `patches/gfx_vscounters.tsv` byte swap cannot do it. Probe paint
reverted; nothing shipped but the tool.

### Pass-59 correction
"raw tile art in the `0x800000` block, two 12x12 glyphs pinned at `0x802000-0x802200` /
`0x805400-0x805600`" - the block-local picture was wrong: the live carriers are the shared
`0x841xxx-0x842xxx` ranges plus OBJ runs; `screenprobe`'s `runtime` label was right.

### Battery
No row moves from this pass (the probe paint was reverted).
