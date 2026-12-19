## Pass 199 (2026-12-19): the landing confirms the clean pack target and the maskA-maskB-tone coupling, but the toned narrow-branch probe renders an empty pill because the s44-sl-r8 indices and the row-window offset are unco-adjusted defect-geometry state

## What this pass was
The defect-2 pill-geometry LANDING slot (PillGeometry, work/p198/ resumed into work/p199/). Pass 198
attributed the shipped bars to the 0x08042C06 stager narrow path and prescribed a narrow-branch
instruction rewrite; this slot was to land it. Steps: (1) re-derive the full stager pipeline from
disasm to confirm the attribution and the clean target; (2) dump the maskA/maskB/tone tables to pin
what the rewrite must co-adjust; (3) evaluate the first landing probe (the toned narrow-branch
rewrite) on a scratch copy via the cold-boot name-entry route shots; (4) determine the landing
blocker and the exact remaining work. No patches/*.tsv row changed, so no coordinator build was
required for this slot's commit.

## What was established
1. **Attribution re-confirmed instruction-exact; the clean target is pinned.** The window term
(`subs r3,r1,#4` at `0x42B6A`) lands `src = row_start - 2`; the defect narrow pack (`lsrs r2,#4` at
`0x42BAC`, `lsls r0,#0x1c` at `0x42BB0`) drops px5 and lands px0-px4 at n3-n7. The clean target is a
direct le32 of the 3 art bytes (b2,b3,b4) -> px0-px5 at n0-n5, matching the additive old+w store and
the drawer's 6 px / n0-n5 read (`tests/test_pill_stager_geometry.py::clean_band_word`, which the
pass-198 slot added). The narrow leg is what half-width EN ASCII hits; JP full-width kana rides the
wide leg (s60!=0), which is why JP renders clean on the same shared stager code.
2. **The mask/tone state is nibble-position masks indexed by s44, sl and r8.** maskA[s44]
(`0x08689D68`): `FFFFFFFF, FFFFFFF0, FFFFFF00, FFFFF000, ...` clears the low s44 nibbles. maskB[sl]
(`0x08689D88`): `0000000F, 000000FF, 00000FFF, 0000FFFF, 000FFFFF, 00FFFFFF, ...` keeps the low sl+1
nibbles. The tone loop (`0x42BEA-0x42BFE`) ANDs the word with `tone[r8/4 + j]` (`0x08689DA8`, one
nibble-mask per entry) and adds the addend at `sp+r8+4+4j`, for `j = 0..(sl - s44)`. `r8 = s44*4` is
computed once at `0x42B46`, OUTSIDE the row loop (`0x42B48-0x42C0E`), from the ORIGINAL s44.
3. **A clean glyph needs s44=0, sl>=5 and r8=0 co-adjusted together.** For px0-px5 at n0-n5 to
survive to the store: maskA must not clear them (s44=0 -> maskA[0]=0xFFFFFFFF, or the gate skipped),
maskB must keep n0-n5 (sl>=5 -> maskB[5]=0x00FFFFFF), and the tone loop must tone n0-n5 (r8/4=0 ->
r8=0). These three indices are defect-geometry state, not constants of the pack.
4. **The first landing probe (toned) rewrote the pack and s44 but not r8/sl, and renders an empty
pill.** The toned patch (`work/p199/patch_toned.py`, applied to `work/p199/scratch.gba`, verified at
`0x42B98` = `9a78 d878 0002 0243 1879 0004 0243 0021 1191` + nops) sets s44=0 and keeps r8=12; the
tone loop counters from 0 against a base of r8=12 (a 3-entry skew, toning n3-n7 instead of n0-n5) and
maskB/sl was never co-adjusted. The cold-boot name-entry shots (`work/p199/shots_toned` at
f1220/f1300/f1500/f1700) show the bars GONE but the pill EMPTY: the pack fix removed the bars, the
un-co-adjusted mask/tone (and an unconfirmed row-window offset - the probe assumes rnd=-1, i.e.
src=row_start-2) suppressed the clean glyph. `fix_pill` (zeroed r8 via `mov r8,r1`) and the toned
probe (kept r8=12) bracket the failure: neither co-adjusts all of s44/sl/r8, and neither confirms the
window offset.

## Landing blocker
The narrow-branch rewrite is necessary but not sufficient. A correct landing must co-adjust s44
(maskA index), sl/r10 (maskB index) and r8 (tone base) simultaneously, confirm the row-window offset
(rnd) is constant across glyphs, and prove with cold-boot route shots + a vision read. r8 is computed
outside the row loop (`0x42B46`), sl (r10) is set by the caller, and the tone addends live in the
stack frame (`sp+r8+4`) - all shared across glyphs - so the co-adjustment is not a local constant
patch. Any replacement hook must also preserve lr and the native store pair (gate-2 lesson). This
slot delivers the confirmed attribution, the clean target, the table semantics and the failure
analysis; the co-adjusted rewrite + rnd probe + mgba proof remain.

## Next
A landing slot should: in the narrow branch set s44=0 AND r8=0, confirm sl>=5 for the pill glyphs
(probe r10 on scratch), keep the additive old+w store and the native store pair, confirm rnd is
constant across glyphs, and prove the pill renders clean half-width 6x12 body glyphs at 6 px via
cold-boot name-entry route shots + vision reads. The dialog surface (pass 197), queue codes, 13-byte
save write and SRAM units stay untouched.
Entry: this file.