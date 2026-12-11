## Pass 115 (2026-12-11): all-text-small glyphs looked into - no smaller font exists, and the printer is already at the CJK floor

## Report

The user's task (message cut off at "...use small glyph"): look into making all the text use
small glyphs. Investigation only - no ROM, text or stage change; findings + options sent in
the report, awaiting the user's pick.

The landscape - every text surface, its glyph size, its EN state:

| Surface | Glyph size | EN state |
|---|---|---|
| Engine printer (bubbles, dialog boxes, menus) | ~11 px JP / ~6.8 px ASCII; per-object knobs: advance i16 at printer `+0x11C`, line height u16 at `+0x11E` | same font as JP; v0.6 verified it fits |
| Plate/label art (rank names, mode bars, counters) | 8 px glyph runs, 16x12 sprites, proportional Latin 3-10 px | redrawn where needed |
| Name-entry keyboard | 15x7 grid, 16x14 pitch, ~12 px glyphs | largest text art; Latin panel only (decisions 13/23) |
| Title attract card | ~12 px JP | Japanese by ruling 19 |

Why "all text in small glyphs" is not a patch-level change:
1. **No smaller glyph set exists anywhere in the cart.** The kana-atlas carrier sweep found no
   per-glyph SJIS->atlas index table; the only SJIS-ordered grid is the keyboard's own cell
   order; carriers are fixed-size bitmap art. Glyph art is bitmap - there is no scalable font
   to retune.
2. **The per-object knobs resize lines, not glyphs.** `+0x11C`/`+0x11E` set advance/line-height
   per printer object; shrinking the advance below the art width just overlaps glyphs.
3. **The printer font is already at the CJK legibility floor.** ~11 px JP advance is at/below
   the ~12 px conventional minimum for legible kanji bitmaps - the JP original ships at this
   size (the EN build repoints strings only, same bundled font, proven on-screen since pass 16).
   A smaller set means redesigning thousands of kanji/kana, rewiring every per-object metric
   and re-laying-out every box: weeks of art work, real illegibility risk, all 25 screens
   touched.
4. **v0.6 already solved fitting** via measured-width wrapping (composer `0x08040744`) + box
   resizing; the 25-screen battery verified English fits everywhere.

Options sent: **A** status quo (recommended - text fits, reads well, font is at the floor);
**B** targeted reduction (the name-entry keyboard cells are the only candidate - scoped
per-surface art-record work, provable on a scratch ROM, but the decisions kept the
input-method art as-is); **C** full font redesign - only with a concrete motivation (a screen
where text truly doesn't fit); cost as above. The message was cut off, so the report asked
which direction was meant.

## Facts moved
- `docs/re/ramwp.md`: the printer object base `0x0202FA68` row - record buffer `obj+0x10`
  (= `0x0202FA78`; the buffer address never appears as a literal - consumers compute
  `obj+0x10`), full-width advance i16 at `+0x11C` (the composer's width table), line height
  u16 at `+0x11E` (half-width path = advance/2); the composer `0x08040744` wraps at measured
  widths, max 64 records per string (loop head `0x040B28`); the base's only literal references
  are the three pool slots `0x080400D4`/`0x08040168`/`0x080401DC`, all in the code block just
  before the composer. Evidence: 2026-12-11 byte search + `tools/disasm.py` (small-glyphs
  look-into).
- No ROM/text/stage change; no build, battery or smoke re-run (nothing rendered changed).