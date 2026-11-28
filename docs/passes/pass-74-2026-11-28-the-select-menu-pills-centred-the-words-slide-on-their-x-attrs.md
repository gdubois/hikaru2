## Pass 74 (2026-11-28): the SELECT-menu pills centred, the words slide on their x_attrs

### Scope
The user's visual QA on the free-play SELECT menu: the ten English bar labels sit
visibly off-centre in the JP pill art (the pills themselves are untouched engine art,
so centring has to happen on the label side). Copy rule 16 applies: text inside drawn
chrome must centre on the chrome, not on the canvas.

### What was done
- Measured the pill interiors off the JP battery frame (work/qa/p75): left column
  interior x10..70 (centre 40), right column x84..148 (centre 116) - both columns
  identical per row.
- Decoded the painted plate from `patches/gfx_matchbars.tsv` (pair 0xB736CC): the ten
  words' ink centres sit 0.5-4.5 px left of their pill centres (worst: HINT -4.5,
  UNDO -3.5). The JP original has the same skew, so this only became visible with the
  Latin words' shorter ink runs.
- Fix = OBJ slot slide, not tile move: `ATTR_DX` in `tools/gfx_hg05plate.py` shifts
  each word's x_attr u16s (bits 0..8) by +1..+4 px in `repaint()`; the tile bytes
  never move, the pill art never moves. 18 attribute bytes ride the same stage TSV.
- Grammar fact paid for: in the HG02 item record `[u16 y_attr][u16 x_attr][u16 tile]
  [u16 0]` the x_attr is the **second** u16 (pair+0x10+i*8+2) and the 0x8000 shape bit
  can ride either word - a first attempt wrote at +4 (the tile index) and was caught
  by the ROM-side ink reader before any shot.
- text-index g04 widened to `0xB736CC+0xA0` so the record range is declared;
  `docs/text-index.md` regenerated.
- Tests: `test_gfx_hg05plate` invariants now allow the declared x_attr slots (palette
  check skips coordinate bytes); new in `test_gfx_freeplay`: the matchbars stage
  round-trips from SPEC+ATTR_DX, and every word's ink centre must sit within 2 px of
  its pill centre (decodes runs + x_attrs from the patched ROM).

### Verification
- `tools/check.py`: 347 passed, 12 skipped.
- Screen battery: all 22 rows as expected; the single `freeplay_menu` baseline change
  is this pass (re-measured with `--update-baseline`), visual read of
  `work/qa/shots/freeplay_menu_en.png` (f6900, PASS highlighted) - labels centred,
  no label clipped by the pill, highlight state intact.
- New build sha1 `954944e67921cc645addf028c03336166deadcc6`.

### Not done
- The other HG02 label families (menu bars, value pills) were NOT re-centred - their
  words already pass visual QA; ATTR_DX is keyed per pair, so they can join later.
