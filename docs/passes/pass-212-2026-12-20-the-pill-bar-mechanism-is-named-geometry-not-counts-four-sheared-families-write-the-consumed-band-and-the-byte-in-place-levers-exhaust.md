## Pass 212 (2026-12-20): the pill-bar mechanism is named - geometry, not counts - four sheared families write the consumed band and the byte-in-place levers exhaust

Slot: PillGeom212 (task agent, 1h18m). No commits; no build/, qa_shots, or ROM writes. Artifacts under
`work/p212/` (ephemeral): `STEP_REPORT.md`, census logs, band decodes, dma3 logs, shot dirs, scratch
ROMs. This entry embeds the load-bearing facts because `work/` does not survive.

## STEP 0 - the untrusted IRC claims, re-derived: SUPPORTED
Three legal-encoding scratch edits rebuilt from scratch (0x46C0 nops only, zero 0xBF00; every halfword
capstone-verified against shipped): F2true (pack triple nopped @0x42BAC/0xAE/0xB0), F4true (leg-gate
beq nopped @0x42B70), cleanlegal (narrow-leg pack corrected to le24 @0x42B98-0x42BB2), plus a
drawer scratch (DAD-base shift #6->#7 @0x080072FE). Per run over `tools/routes/name_entry_type.txt`:
- store census identical on all four builds and shipped: 312 hits = pc 0x08042B4E x60 + pc 0x08042C0A
  x60 (repaired glyphsrc, range 0x020329B8:0x140:4, f1160-1200).
- ILLEGAL_OP = 0 on every run (the pass-211 nop-fault artifact is gone with 0x46C0).
- band decode at f1200/f1700: pack-region words DIFFER shipped-vs-edits - the edits are not no-ops
  in the band.
- vision reads of f1220/1300/1500/1700 on all four builds: the identical white W/M/V bar pill at every
  frame; pill-box pixel diff (x140-214, y26-44) 45-94 px of 1500 per frame; color histograms identical.
Verdict: store count and packed values are NOT the levers; geometry carries the defect.

## STEP 1 - family mapping (detail census, shipped, f1167 draw window)
Consumed band proven = words 8-39 (VRAM 0x6000C020-0x6000C09F = pill interior tiles 1-4): the row-0
DMA copies band[0:0x800] byte-exact to 0x6000C000 at f1200; row 1's source is all-zero. Writers
(store-pc 0x08042C0A hits grouped by (r4, word)):
- A c=-8 (r4=8): words 9-15 (0x020329DC-F4), 7 stores, ink values; tile 1 rows 1-7; row 0 NEVER written.
- B c=-4 (r4=1): words 17-23 (0x020329FC-0x02032A14), 7 stores, ~zero values; tile 2 rows 1-7; row 0
  NEVER written.
- C c=+16 (r4=8): words 24-28 (0x02032A18-28), 5 stores, mixed; tile 3 rows 0-4 only; rows 5-7 never.
- D c=+20 (r4=1): words 32-36 (0x02032A38-48), 5 stores, all zero at f1167; tile 4 rows 0-4 only.
- re-stage families (c=-7, c=+17): no hits in this window (re-stage only on re-entry).
FOUR families write the consumed band, with sheared row coverage (A/B miss tile row 0; C/D short rows
5-7) - a single-family fix cannot clean it; geometry, not values, carries the defect.

## STEP 2 - DMA3 consumption: the 7px/6px field FALSIFIED
Traces (shipped, cleanlegal, drawer scratch) put hardware bps on the drawer stores 0x08007318/7322/732C:
24 hits/1200f on every build = 4 draw calls (f786/819/1168/1187) x 2 row programs; per program
SAD = B + row*0x1000 (B=0x020329B8), DAD = 0x60000000 + ((arg1+arg3)<<6) + row*0x1000,
CNT = 0x80000800 (enable, immediate, 1024 words = 2048 B). Every field is row-granular; none encodes
horizontal pixel pitch. The single-constant drawer scratch (0x080072FE 0x0183->0x01C3, lsls #6->#7)
moves DAD to 0x60018000/0x60019000 and the portrait AND the bars vanish from the pill with the whole
span - destination mapping, not pitch. The consumer side carries no correctable lever.

## STEP 3/4 - landing: NOT landed; the contract reported to Main
The sheared row slots come from the per-pass window-base arithmetic chain 0x08042B42-0x08042B6A
(`ldr r5,[sp,#0x44]; lsls r5,#2; mul r0,r3,r0; adds r1,r1,r0; subs r3,r1,#4`), which feeds ALL FOUR
consuming families with per-pass c in {-8,-4,+16,+20} (re-stage {-7,+17}). A uniform byte edit shifts
all families by the same amount and is provably wrong (C/D already start at clean tile-row-0 words 24/32;
A/B start one word late). Per-pass correction (A/B +1 word; C/D row extent) requires changing loop
semantics - a table patch if the per-pass offsets are tabled, else a minimal cave hook - which is beyond
the slot's byte-in-place edit contract. Decision 39 authorizes exactly that expansion; pass 213 carries
it. The caller-level re-invocation trampoline stays ruled NOT authorized. Ship gate stays red until the
pill verdicts re-run green; the dialog surface stays fixed (pass 197).