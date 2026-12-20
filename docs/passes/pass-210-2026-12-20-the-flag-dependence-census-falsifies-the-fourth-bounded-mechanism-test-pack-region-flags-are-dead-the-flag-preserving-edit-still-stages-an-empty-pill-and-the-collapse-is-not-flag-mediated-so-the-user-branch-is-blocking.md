## Pass 210 (2026-12-20): the flag-dependence census falsifies the fourth bounded mechanism test - pack-region flags are dead, the flag-preserving edit still stages an empty pill, and the collapse is not flag-mediated - so the user branch is blocking

## What this pass was
The coordinator-ruling-gated fourth bounded mechanism test (PillGeometry, work/p198/). Pass 209
closed the parked landing space (its three named probes falsified) and left exactly one bounded
step: the flag-dependence test across the 0x42B98-0x42BB3 pack-region boundary. The question it
answers: does the in-place store-collapse that every pack-region edit reproduces (passes 200/206)
ride on a pack-region flag that a downstream branch consumes, or is the collapse flag-independent?
This slot ran it as a static census (tools/pill_flag_census.py) plus a flag-preserving clean-pack
traced run under work/p198/. Investigation slot: no patches/ writes, no build, no on-screen fix
proof gate.

## What was established
1. **The flag-dependence census falsifies the hypothesis statically: every pack-region flag is
overwritten before any consumer.** tools/pill_flag_census.py disassembles the row-loop
0x08042B48-0x08042C0E on the shipped build and:
   - split-half check: no 32-bit (4-byte) Thumb instruction spans any byte of the pack region
     0x08042B98-0x08042BB3, so a same-size 16-bit halfword substitution cannot desync the stream;
   - lists 9 flag writers inside the pack region (the lsls/orrs/lsrs/adds pack chain, last write
     0x042BB2);
   - walks every branch consumer in (0x42BB3, 0x42C06] back to its nearest preceding flag write.
   All 5 consumers (ble 0x042BB8, bgt 0x042BC8, bgt 0x042BDE, beq 0x042BF0, ble 0x042BFE) have
   their flags set by an intervening write (cmp/adds at 0x042BB6/0x042BC6/0x042BDC/0x042BEE/
   0x042BFC), never by a pack-region write. VERDICT: 0 consumer(s) read a live pack-region flag;
   every consumer's flags come from an intervening write -> pack-region flags are DEAD (hypothesis
   falsified statically).

2. **The flag-preserving clean-pack traced run still stages an empty pill.** scratch_flagpres.gba
(applies the flag-preserving clean-pack edit) on the name-entry route (frames f1220/1300/1500/1700)
renders the keyboard intact but the pill band EMPTY - the defect bars are gone and no clean glyphs
appear either, i.e. the composite stores collapse to zero rather than landing the narrow pack. All
four frames are byte-identical (md5 46626466dab0640041c211b899d935c7). This is the dynamic
counterpart to the census: the edit's effect is not routed through live flags (the census already
proved they are dead); it reproduces the store-collapse signature passes 200/206 pinned.

## What this closes
The flag-dependence hypothesis - that the in-place-edit collapse is mediated by pack-region flags
consumed downstream - is falsified on two independent axes: the static census shows no live
pack-region flag reaches any consumer, and the flag-preserving edit reproduces the empty-pill
collapse. The flag lever (0x42B98-0x42BB3) is closed. Combined with the eight falsified levers
(passes 200-208) and the three named probes (pass 209), the bounded mechanism space for the
defect-2 pill bars is exhausted. Per the pass-209 Resume ruling, the branch to the user is now
blocking: release with the pill bars documented as a known defect, or a dedicated open-ended RE
slot.

## Notes
- Census: tools/pill_flag_census.py (this slot). Verdict line on the shipped build
  (build/Hikaru no Go 2 (English).gba): "0 consumer(s) read a live pack-region flag; every
  consumer's flags come from an intervening write -> pack-region flags are DEAD (hypothesis
  falsified statically)".
- Traced run: work/p198/scratch_flagpres.gba + work/p198/flagpres/scratch_flagpres_gba_f001{220,
  300,500,700}.png (all four frames byte-identical, md5 46626466dab0640041c211b899d935c7: keyboard
  intact, pill band empty).
- No patches/*.tsv row changed; no coordinator build was required for this slot's commit.
Entry: this file.