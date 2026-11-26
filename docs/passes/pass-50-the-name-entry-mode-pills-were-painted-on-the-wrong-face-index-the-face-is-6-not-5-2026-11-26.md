## Pass 50 - the name-entry mode pills were painted on the wrong face index: the face is 6, not 5 (2026-11-26)
### Scope
Playtest bug 2: the three mode buttons on the name-entry screen (HIRAGANA / KATAKANA / A-Z 0-9) read
"too dark" next to the Japanese capsules. Root cause in `tools/gfx_nameblob.py`, restaged
`patches/gfx_nameentry_pills.tsv` (459 -> 297 B). No text, route or other stage changed; proof in
`work/gfx/p48/`.
### Root cause
Pass 26 declared the blank-to face index as 5, believing it the pill face. Byte profile of the capsule
(`work/gfx/p48/pillprofile.py`): the button face is index 6 (198); 5 (148) is the panel grey *around*
the pill, and 1/2/3/4/7 are the pill's cap/bevel shading plus glyph anti-alias. Pass 26's flat
"blank every pixel that is not the face" therefore erased the capsule's own face pixels and its
shading inside the declared box, and its box x-bounds were wrong too (x112/152/192 as the capsule
edges; the capsules are 36 px at x origins 116/152/188, sharing a 2-px bevel bar). 185 stage rows were
pure chrome pixels - every one of them a visible darkening of the pill ends and rims.
### The fix
- SPEC face index 5 -> 6; `PILL_X = (116, 152, 188)`, `PILL_W = 36` as the capsule geometry.
- `face_span(rom, px2rom, ox, y)`: per row inside the capsule, walk inward from both capsule ends to
  the first face-6 pixel; blanking clears only pixels inside that span, chrome rim rows (no face
  pixel) are skipped entirely, and typesetting refuses any ink pixel that lands outside the row's
  face span (raise: "falls on the capsule chrome - re-measure").
- Regeneration path unchanged: `python3 -X utf8 tools/gfx_nameblob.py ROM --map
  tools/nameentry_tiles.txt --stage pills --out SCRATCH.gba --tsv patches/gfx_nameentry_pills.tsv`.
### Byte-level proof
- Old stage 459 rows vs new 297: 185 rows removed (rim/cap bytes now byte-identical to the base ROM),
  23 added (in-span pixels that pass 26 left as 5 and the corrected face blanks to 6).
- New write split: 148 glyph px erased to face 6 / 149 ink px set to 7 - the JP glyph pixels.
- Independent capsule-band sweep (x116-223, y112-127 through `tools/nameentry_tiles.txt`): 297 changed
  px, **0 outside that row's face span**; outside the spans every byte is identical to the base.
- `tests/test_gfx_nameblob.py` green against the restaged TSV (round-trip byte-for-byte, carrier
  slack, wrong-face guard); docstring now pins the chrome-guard write set.
### Shots (flagged for coordinator eyes)
`work/gfx/p48/eyes_pills_f900.png`, `eyes_pills_f1015.png`, `eyes_pills_f1060.png` - fixed scratch ROM
(left) vs base JP (right), pill crop `108,108,120,26` zoom 4: face brightness, cap curves and trim
now match the JP capsules. `eyes_pills_f1015_oldvsnew.png` - fixed (left) vs the currently shipped
pass-26 stage (right): the shipped pill faces are visibly the darker grey block.
### Battery expectation (coordinator re-run; `tools/qa_baseline.tsv` rows will move)
- `name_entry` f1015: 511 -> 311 px, bbox x[41,220] y[30,123] -> x[41,219] y[30,123] (pill diff pixels
  459 -> 259 after the label blanking below, pill bbox x[121,220] y[116,123] -> x[122,219] y[116,123]).
- `name_entry_female` f1060: 519 -> 319 px, x1 220 -> 219; the BOY/GIRL bands unchanged.
### Ruling 13 follow-up: the kana pill labels blanked (same stage)
The coordinator ruled in: the HIRAGANA/KATAKANA pills are dead affordances under the single A-Z
panel, so their JP labels are erased to the face inside the capsule span (SPEC word `""` = blank the
label, set no ink); the A-Z 0-9 label stays. Stage 297 -> 259 B (233 erases to 6, 26 inks to 7);
capsule chrome still byte-identical. Proofs `work/gfx/p48/eyes_pills_v2_f1015.png` /
`eyes_pills_v2_f1060.png` (blank pills + A-Z 0-9 vs JP pills);
`tests/test_gfx_nameblob.py::test_kana_pill_labels_blanked` pins no ink left of x188.
