## Pass 135 (2026-12-14): run 7 resolves the pill band art as code-driven not positional; the exact slice formula and the narrow index stay open

User-funded continuation of the narrow-name investigation (run 7, after run 6 /
pass 134). Two probes were dispatched on the two remaining pins. Pin 2's
positional-vs-code question is RESOLVED - the pill band art is CODE-derived -
but the exact code->art formula stays open; pin 5 stays open with the printer
control fields ruled out as the index carrier. The §6 scratch repaint proof is
NOT attempted: it is gated on both pins resolving with evidence. No ROM/text/
stage change; the pitch rows stay UNSHIPPED. Full evidence in
docs/re/name-entry-doubling.md §9 addendum 6.

Method: new route tools/routes/name_entry_distinct.txt types six DIFFERENT
glyphs (a R a R a R a R a; the composer computes code = col(+0x1E) +
row(+0x1F)*15 off the hiragana mode table 0x086880B4, so each R advances col
and the next A types the following entry: ぬ 0x82CA idx 62 / ね 0x82CB idx 63 /
の 0x82CC idx 64 / わ 0x82ED idx 65 / っ 0x82C1 idx 90 after the cursor jump
(5,4)->(0,6)). This breaks the name_entry_type.txt tie where all six presses
landed 0x82CA. Probes via tools/glyphsrc.py (ramwp harness + stack/art-chain
dumps): SRCBUF band write-watchpoints (a narrow 64-WP span and a wide 128-WP
span) and printer control-field write-watchpoints. Logs in work/run7/
(distinct_band.log, distinct_band_wide.log, distinct_pillctl.log).

- Pin 2 (code->slice) positional-vs-code RESOLVED as CODE-derived. Slot 3 is
  the discriminator - the only slot taking two different codes at the SAME
  position (press 4 = わ 0x82ED idx 65, press 5 = っ 0x82C1 idx 90, both slot
  3). The wide SRCBUF watch (128 WP from 0x020329B8, span ..0x02032BB8) on the
  staging frames f1275/f1311: the slot-3 cell region 0x02032AFC..0x02032B94 is
  filled with わ glyph art (4bpp pixels 07900000 / 98988000 ...) but blank with
  っ (00000000, or edge-only 00000007/8); 26 addresses differ, all in that
  region. Position constant, code changed, band changed -> code-driven. Caveat:
  っ is a small kana (possible special case), but causality is code-driven
  either way. OPEN: the exact code->art formula - the band is COMPUTED
  (function 1 packs/masks/accumulates the record fields [r3]), not a verbatim
  64-byte ROM-slice copy. Staging corrected vs addendum 5: the ART writer is
  0x42C0A (str r0,[r2], x1/press); the CLEAR is the fill helper 0xA4D4 (stm
  r0!,{r1} from 0xA4CC, fills 0, x1/press, lr 0x042C87), clear-then-write;
  function 1's [r3] -> ROM-art indexing is untraced.
- Pin 5 (narrow index) OPEN; the control fields are ruled out as the carrier.
  Write-watch on 6 printer fields from 0x0201C8A8 (+0xC4..+0xCE: x/y base,
  width-mul, pitch, y-halved) over typing: ONLY +0xC8 (0x0201C8AC width-mul)
  is written - 336 hits, pc 0x008EE8 (strb, lr 0x00AB45), constant 0x0C, a
  per-frame refresh; +0xCC/+0xCE are never written during typing. The fields
  are static per glyph/press, so they cannot carry the per-glyph atlas index;
  the 0x40EA6-0x40EB4 candidate is neither verified nor refuted. (Only the pill
  surface was watched; the static fields already rule it out as the carrier.)
  The fetch-burst atlas index (0x40EBC / 0x40EFA / 0x40FB0 / 0x40FF4) remains
  untraced.
- Repaint proof NOT attempted (gated on both pins). Pitch rows 7321028/225542
  stay UNSHIPPED. New tooling committed: tools/glyphsrc.py + the distinct-code
  route tools/routes/name_entry_distinct.txt. Next probes recorded in §9
  addendum 6.