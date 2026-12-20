## Pass 208 (2026-12-20): the pill handler is not among the seven printer callers, bank mapping falsifies the pin, yet the clean printer is VRAM-direct tilemap and its callable signature stays undrivable, so the reroute parks
## What this pass was
The printer-reroute slot (PillGeometry continuation, work/p208/), on Main's pass-208 mandate:
(1) pin the pill surface handler among the seven printer-core callers with a pill-window trace;
(2) derive a callable (string, x, y) signature from 0x08040744 + the handler prologue, proving the
printer core's output destination first; (3) cave the reroute if the destination is independent;
(4-6) proof gates, early-end rule: a step-1/2 falsification with probe evidence is a valid end.
Probes ran on work/p208/ref.gba (build ROM copy) with routes name_entry_type and name_commit6;
all logs parked under work/p208/ (handler.log, dest.log, tilemap*.log, dlgobj.log).
## What was established
1. **Step 1 falsified: the pill handler is not among the seven callers - the bank map voids the
pin.** The overlay entry column at ROM 0x0C92AC lists one dest per 64KB window (0x0814-0x0828).
On the name-entry screen the queue reads fire at pc 0x0816ACA6/0x0816ACB2 with saved return
0x0816AC95 and [sp+44]=0x08043259 (dispatcher leg): the pill name chain runs through the 0x0816
window's handler. That window's ROM image is not linear (ROM 0x16AC90-0x16ACC0 is zero padding),
so the handler is statically unmappable, and the seven callers (0x14FB38, 0x150084, 0x24B92C,
0x24D30A, 0x24D714, 0x24DE68, 0x24E00A) live in windows that are not mapped on the name-entry
screen and therefore cannot fire there. The "handler whose pc family fires" pin is void; the
seven-caller spine Main handed is dead on this screen.
2. **Step 2 destination proof: the clean printer is VRAM-direct tilemap, independent of the
stager band - the lever is not dead on destination.** Zero writes to the pill band
(0x020329B8+slot*64) on the commit route. The dialog name lands as CPU tilemap stores at
0x0600C1A3+ (block-0 map; the f1300-to-f1440 VRAM diff shows the map run 0xC1A3 len 0x107A,
tile-data runs 0xF300 len 0x16B and 0x17B0B len 0x70 appearing between name entry and dialog).
The clean printer chain is entry 0x08008054 (push {r4,lr}; object table 0x0201C82C+idx*0x10 via
(r0-0x8C-0x0201C7A0)>>4) -> bl 0x08008088 -> blit loop 0x08008120-0x080081A8 (DMA3 busy-wait at
0x40000D4; store family pc 0x08008192). The pill, by contrast, stages pixels through the stager
band and DMAs tile data at 0x06000000+ via the drawer row loop. Two disjoint output domains:
tilemap indices vs band-staged tile data.
3. **The callable signature stays undrivable, which falsifies the reroute as specified.**
(a) 0x08040744 is a layout engine (push {r4-r7,lr}, r10 save, sub sp #0x78), not a (string, x, y)
callable. (b) The printer object fields peeked at f1599 (obj0 0x01200F00/0x0000008C/0x00001010/
0x7F220042; obj1 0x080F/0x294/0x1000/0x7F120073) hold geometry, not a string pointer; the string
source at draw time is unresolved, and the queue is not read at dialog draw time (zero queue hits
f1560-1700). (c) The clean printer's tile domain appears between name entry and dialog (VRAM
diff), while the pill row's tilemap references band-staged tile data: a tilemap-index reroute at
name-entry time would reference tiles the name-entry screen does not own. (d) The handler prologue
contract is unreadable because the 0x0816 overlay image is not linear in ROM and no loader literal
for the 0x0C92AC table exists in 0..4MB.
Per the early-end rule, the slot parks here: the reroute as specified has no callable target on
the name-entry screen, and inventing one (tilemap-direct cave synthesizing a string source, or
forcing a font-tile load) is a new hypothesis the mandate forbids.
## Head-start for the next slot (named missing pieces)
- Overlay loader / image offset for the 0x0816 window (the pill handler's home bank): search
beyond 0..4MB for the loader, or dump the window at runtime from a running emulator and diff
against ROM regions to locate its compressed image.
- The printer's draw-time string source: watchpoint reads around 0x08008088/0x08008120 on the
dialog route with a wider EWRAM range to catch the string fetch the object fields do not hold.
- Who writes the pill row's tilemap entries (the map-side half of the band path): watchpoint
writes to the block-0 map rows near the pill screen row on the name-entry route.
- Constant carry-over: queue 0x0202FFB8 stride 7 narrow 0x0057 (pass 196/197); band 0x020329B8
+slot*64 (pass 174); drawer row loop 0x080072E4-4A with band ptr at object +0x1E; clean printer
entry 0x08008054 / blit 0x08008120 / store pc 0x08008192; dialog map run 0x0600C1A3; f1440 shot
work/p208/ref_gba_f001440.png shows the clean dialog name next to the shipped bars.
## Notes for the coordinator
- No patches/*.tsv row changed; no commit-point ping due.
- Commit glob: docs/passes/pass-208-*.md, docs/status.md. Logs stay parked under work/p208/.
Entry: this file.
