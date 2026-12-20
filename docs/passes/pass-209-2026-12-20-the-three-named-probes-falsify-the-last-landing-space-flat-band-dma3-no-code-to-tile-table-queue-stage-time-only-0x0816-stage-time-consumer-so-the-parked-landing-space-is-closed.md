## Pass 209 (2026-12-20): the three named probes falsify the last landing space - flat band DMA3, no code-to-tile table, queue stage-time only, 0x0816 stage-time consumer - so the parked landing space is closed
## What this pass was
The defect-2 pill fix's last bounded-investigation slot (PillGeometry, work/p209/). Pass 208 parked
three named probes as the only untried landing space after eight falsified levers (passes 200-208):
(iii) the pill tilemap writer - a data-addressable code->tile table would make the data-side redirect
a landing candidate on the full proof gate; (ii) the printer draw-time string source; (i) the 0x0816
overlay loader offset. This slot ran all three as bounded watchpoint traces under work/p209/,
fact+log per probe, early-end per probe; probe (iii) ran first because its table result is the only
data-side landing candidate left. Investigation slot: watchpoint traces of the name-entry route, no
patches/ writes, no build, no on-screen proof gate.
## What was established
1. **Probe (iii) - the pill tilemap writer: the draw path is a flat band DMA3 with no code->tile
transform, so the data-side redirect has no table to address.** Watchpoints on the pill-row VRAM
window (0x0600C080+) and the dialog window (0x0600C000+) put the DMA3 drawer at pc 0x08007330 as the
dominant writer (pillmap.log x670, pillmap2.log x542, dlgmap.log x13466 hits). The stager band
0x020329B8 (pass-174 layout) reaches VRAM as a flat copy with no code->tile index transform in the
draw path, so a data-side code->tile redirect has nothing to redirect. The pc=0x0000001C rows
(pillmap/pillmap2 x98, dlgmap x2918) are watchpoint artifacts (GBA soft-reset vector region), not
real writers. Landing candidate falsified.
2. **Probe (ii) - the printer draw-time string source: the queue 0x0202FFB8 is a stage-time
structure, never touched at draw time.** qread2.log (armed f1215) catches the queue read at stage
time by the 0x0816 handler (pc 0x0816AC9C/0x0816ACA6, lr=0x08042CA5) and the producer family
(pc 0x08040D5E), the handler walking the remap table 0x08E2246C+ (`ldrh r4,[r3]`, `ldrh r0,[r2,r5]`).
At draw time the queue is untouched: qread.log (armed f1395) ran 1460 frames / 0 read hits,
qread3.log (armed f1440) ran 1560 frames / 0 read hits, qwrite.log (armed f1395) ran 1560 frames /
0 write hits. So the printer's draw-time string source is NOT the queue - the
reroute-patch-the-queue-at-draw-time hypothesis is falsified.
3. **Probe (i) - the 0x0816 overlay handler: live but a stage-time record consumer, not a draw-time
band lever, with no redirectable loader offset.** scratchw.log (armed f1215, write watchpoints at
state 0x0202A9E0) catches the handler 3 times (f1221/1239/1257) at pc 0x0816AC98 with lr=0x08042CA5
(stager region), `bl 0x40df0` (producer) and `str r0,[r4]` into state 0x0202A9E0; ran 1274 frames /
3 hits. With probe (ii) it is the stage-time record encoder (reads the queue + remap table, calls the
producer, writes state), not the draw-time band writer - the band is DMA3'd by the drawer at draw
time (probe iii) - and the trace exposes no redirectable overlay-loader offset. Landing candidate
falsified.
## What this closes
All three named probes falsify their landing-candidate hypotheses. Combined with the eight falsified
levers (passes 200-208), the parked bounded fix space for the defect-2 pill bars is exhausted: the
draw path is flat, the queue is stage-time only, and the 0x0816 handler is a stage-time consumer.
The remaining items are outside this slot's gates - a coordinator ruling for the fourth bounded
mechanism test (flag dependence across the 0x42B98-0x42BB3 region boundary), and, if that falsifies,
the user decision between releasing with the pill bars documented as a known defect or a dedicated
open-ended RE slot.
## Notes
- Probe logs: work/p209/{pillmap,pillmap2,dlgmap,qread,qread2,qread3,qwrite,scratchw}.log.
- The pc=0x0000001C rows are watchpoint artifacts (GBA soft-reset vector region); the dominant real
writer is the DMA3 drawer at 0x08007330.
- The remap table 0x08E2246C is walked by the 0x0816 handler at stage time (probe ii), not in the
draw path, so it does not reopen the data-side redirect that probe (iii) closed.
- No patches/*.tsv row changed; no coordinator build was required for this slot's commit.
Entry: this file.