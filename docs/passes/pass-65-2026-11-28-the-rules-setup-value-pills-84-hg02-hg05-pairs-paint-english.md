## Pass 65 (2026-11-28): the rules-setup value pills - 84 HG02+HG05 pairs paint English

### Scope
Next item 1 of the standing plan (pass 62 list): the freeplay/survival rules-setup value rows.
The pass-60 "engine-composited 16x8/8x16 pieces" turned out to be ordinary HG02+HG05 pairs:
each value word is one 32x16 OBJ item (+ an icon, + optional narrow pieces like 路盤/目半/分),
the runs copy verbatim ROM->VRAM (proof: run 0x834B88 byte-exact at VRAM 0x12140 in
`work/gfx/p60/v2600.bin`). So `gfx_hg05plate` carries it with a piece-order table, no new carrier.

### Inventory
`work/gfx/p65/inventory.tsv` - 84 value pairs 0x834B08-0x83C8E8 (pair / HG05 record / item dims /
JP word / EN word / ring / screens), enumerated by scanning every `HG\x02\xcd` record in
0x830000-0x840000 (103 total; 15 pairs 0x8323C0-0x834920 are the bubbly ON/OFF labels, already
English; `0x83C228`/`0x83C3E8` stay JP - 一色碁 + an orphan katakana word, row unreachable).

### Change
- `tools/gfx_hg05plate.py`: `VALUES` table (84 pairs, per-pair on-screen piece order: wide 32x16
  = left OBJ, narrow = right) + `INK = {pair: 10}` (declared black outline: EN caps are black-bodied
  so they survive the light-blue highlight; white caps would vanish). Whole summed canvas cleared,
  then typeset at 1x house caps - unused pieces blank themselves; tile counts never move.
- `patches/gfx_rules_values.tsv`: 169 runs / 27,968 B, span 0x834B48-0x83CEE8; after
  `gfx_freeplay_bands` in `build.py GFX_STAGES`.
- Copy: 5X5/9X9/13X13/19X19, NIGIRI/BLACK/WHITE, komi ring 43 values (`-10.5`..`10.5`,
  `0.5`/`-0.5`), NONE/ON/BEST, NORMAL/REALTIME, 3 DAN, SE ONLY, CHINESE/KOREAN, 2-9 STONE,
  2-9 FREE, 10/20/30 MIN, 1/2 HOUR, 10/30 SEC, 1/3/5 MIN. Word->EN reasons in
  `work/gfx/p65/NOTES.md`.
- `tests/test_gfx_rules_values.py` (round-trip == shipped bytes, piece/fit per pair, runs inside
  declared HG05 runs); `docs/text-index.tsv` row g19 (g18's stale PARKED note -> pointer to g19);
  `docs/text-index.md` regenerated.

### Coordinator verification
Build sha1 `3f3ffc31…` (23 gfx stages); `check.py` 298 passed / 12 skipped; `smoke.py` ok.
Battery: 20 rows byte-equal; the two movers are this stage by design - `survival_course`
4127->4135, `rankrec` 5595->5592 (a komi token) - `tools/qa_baseline.tsv` re-recorded (22 rows,
2 changed). Scratch proof `work/gfx/p65/en_proof.png`: rules f2722 reads `9X9 / NIGIRI / 5.5 /
NONE / NONE / NONE`, support f3826 `NONE / NORMAL / BEST`, kanji-free inside the pills.

### Not checked
Negative-komi pills not shot on the scratch (cursor parked off the rows); the battery frames do
not show a negative komi. 2 baseline rows changed by design (see above).
