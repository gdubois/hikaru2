## Pass 193 (2026-12-19): the additive tone rule converges on 15 of 27 JP band stores and the EWRAM r3 dump shows the read pointer is a scratch register, so the new stop clause fires

## What this pass was
The user-approved free-tail-cave slot for defect 2: derive tone/shadow semantics from JP clean
evidence (base-rom name screen, same route, JP glyphs), author a cave replacing the stager
inner-loop synthesis at 0x08042C06-0x08042C0A, prove on scratch. Step 1 extended the probe
(`tools/glyphsrc.py --r3dump LEN`: hexdump of r3 at every hit) and re-ran the JP route
(`rom/Hikaru no Go 2 (Japan).gba`, route name_commit, band window 0x020329D8:0x80:4, f1150+1300,
log `work/p192/jp2_glyphsrc.log`, 27 detailed stager stores pc=0x08042C0A). Step 2 replayed the
synthesis chain per hit in a simulator (`work/p192/sim_chain.py`) against the probe's own
source-window hexdumps. The chain did not converge on all stores: the residual split is two
families that no tested hypothesis closes, which is the new stop clause Main attached to this
dispatch ("if pad-slot semantics still diverge after the EWRAM dump, that is a new stop clause:
report with dumps"). No cave was authored; no build; no on-surface proof attempted.

## What the EWRAM dump proved (negative, and load-bearing)
At every store hit r3 is NOT the read pointer: it holds a scratch row/pointer value
(0x03007D24/0x03007D30 family whose bytes are EWRAM pointer garbage such as
`20 12 03 02 AC 7D`, or zero runs), never the art row the pack loop consumed. The source the
pack loop actually read is the probe's reconstructed window `src = P + s58*(s64+r6-1-s54) +
rnd(r9/2) - 4` with P = u32[rec+8] (rec = [sp+0x28] = 0x03007DAC on every JP hit; P =
0x087F7B24 for glyph 0, 0x087F91EC for glyph 1), and the probe's `src=` hexdump rows match the
pack output column-for-column on the converging hits. Any cave must take its source from the
rec/P window, not from a live r3 read at store time.

## Converged rule (15 of 27 stores, exact)
Per stager store (4 B row word at 0x020329D8 + off):

- pack over the 6-byte src window b[0..5]: `s60 = [sp+0x60]`; if s60 then
  `pack = u32le(b[0:4])` else `pack = (u32le(b[0:4]) >> 4) | b[4] << 28` (the 1-px lead shift;
  s60 = 0 on every JP hit).
- `w = pack & maskA[s44] & maskB[sl]` with `s44 = [sp+0x44]` (x-clamp), `sl = r10` (row count),
  maskA[k] keeps nibbles k..7, maskB[k] keeps nibbles 0..k.
- tone add: `v = 3*x + 6` with `x = i16[rec+0x12]` (x = 0 on every JP hit, so v = 6); for every
  nibble i of w that is non-zero, `w += v << 4*(s44+i)`. On the converging stores this is the
  whole tone map: JP ink tones 1/2/3 land as 7/8/9 and background 0 stays 0 - the "2bpp->tone
  nibble map" the assignment asked for is not a LUT, it is this per-nibble additive step. It is
  NOT universal: family 2 below is the set of stores where this add is absent or extra, and that
  firing condition is the unresolved residue.
- store: `new = old + w` (the additive store at 0x08042C06; `[sp+0x5c]` is old dst, 0 on
  first-write rows).

These reproduce 15 of the 27 JP stores bit-exact, including every first-write art row of glyph 0
and the whole of the zero rows.

## Residual 12 stores - the divergence the stop clause covers
Two families, both reproduced in `work/p192/sim_chain.py` output:

1. mask-edge family (offs 28, 64, 68, 96, 100, 104, 108): the observed word drops or keeps the
   col-0/col-7 nibble in a pattern neither `maskB[sl]` nor `maskB[sl-1]` produces across the set
   (e.g. off 28 keeps cols 1-6 only while sl = 7; off 96 keeps col 5 while sl = 4).
2. additive-fire family (offs 36, 44, 60, 80): ink is present in the masked pack but the observed
   word carries no tone add at all (off 44: pack nibbles 3,1 at cols 0-1, old = 0x00000799,
   observed new = old), while the converging hits do fire the add on equally-empty old dst.

Hypothesis matrix (sim_chain.py): mb=sl 15/27, mb=sl-1 6/27, mb=sl + gate-on-old-nibble 15/27,
mb=sl-1 + gate 6/27. No variant closes family 2; gate-old changes nothing on family 1.

## What was NOT done (stop clause)
No cave authoring, no TSV stage row, no build, no scratch proof, no dialog gate re-run. The
drawer-side geometry constants stay off-limits; the pinned band layout from passes 190/191 is
unchanged.

## Dumps and pointers
- probe log: `work/p192/jp2_glyphsrc.log` (per hit: regs, 14 stack slots, r3 dump, rec + P dump,
  T row, SRC rec/P/src + src window hexdump, disasm window).
- simulator + hypothesis matrix: `work/p192/sim_chain.py` (run: `python sim_chain.py jp2_glyphsrc.log`).
- probe extension landed with tests: `tools/glyphsrc.py --r3dump`, `tests/test_wp_harness.py`
  (argparse surface + live r3-window line).
- Entry: this file; status Resume rewritten.