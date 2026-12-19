## Pass 181 (2026-12-19): the revert experiment - per-row damage map, dialog works only with both code rows off

## What happened
The predicate-capture thread (passes 176-180) ended without a hook-fire predicate: ramwp range
filter incoherent, trampoline markers never observed, bl encodings disputed between keystone,
capstone and hand-decode. Instead of a sixth slot on the predicate, the coordinator byte-reverted
the two `patches/code_pillnarrow.tsv` code rows on scratch ROMs and vision-read the three legs
(route `name_alnum_confirm` tail + `name_entry_type` demo leg).

## Method
- `work/gfx/p181/scratch_revert.gba`: pass-178 TSV with row 1 (offset 263618, the 0x405C2 hook
  `7df145f9`) reverted to the base bytes `0620b080`; cave2 (row 2) kept.
- `work/gfx/p181/scratch_textonly.gba`: both rows reverted (offsets 263586 and 263618 back to
  base) - the code-side equivalent of the v0.8.3 shipping state.
- Routes and shots: `tools/mgba_run.py`, f1500/f1700/f1900/f2000 (dialog tail) and f1240/f1300
  (demo leg); every frame vision-read.

## Results (config matrix)
- A = row 1 + row 2 (current unreleased build): dialog bubble EMPTY, accept frozen (f1900 ==
  f2000); alnum pill BAR stripes; demo narrow.
- B = row 2 only: dialog opens with the "Name:" label but NO name text; commit stalls; alnum
  pill renders NARROW glyphs (no bars); demo narrow.
- C = neither row: dialog "Name: WWWWWW" (wide) + second line, commits to the mode menu by f2000;
  alnum pill BAR.
- D = row 1 only: dialog stall (pass-175 A/B), alnum BAR, demo BAR.

## What this overturns
Pass 179's "alnum bar is pre-existing (identical hooked vs nohook)" was an artifact: that nohook
NOPed BOTH hook sites, i.e. removed cave2 as well - the bars on its nohook leg are cave2-absent
bars. The corrected per-row damage map: row 1 fixes composer-narrow but stalls the dialog and
turns alnum to BAR; row 2 fixes demo+alnum fullwidth codes but drops the dialog name and stalls
commit; the confirm dialog renders its name correctly ONLY in config C (wide name, v0.8.3
behavior). Every unreleased-build dialog defect traces to one of the two global code rows hitting
the dialog's name-composition path.

## Next
NOP-matrix slice (sites 0x399A8/0x39AA4/0x39FC2, config B then A) to map site-to-surface and
design a dialog-safe gate; predicate capture stays abandoned unless the matrix forces it.