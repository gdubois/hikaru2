## Pass 176 (2026-12-19): the-narrow-hook-cave-cannot-cross-the-prologue-register-contract-dialog-stall-demo-bars-and-the-ink-cap-stay-open
## What this slot did
DemoPillNarrow slot, resumed on the pass-175 findings. Three cave variants were
built, shot and vision-read; none fixed the confirm-dialog stall, so the TSV was
reverted to the exact pass-174 shape and this entry lands the forensics as docs.
## The three disproven cave variants
All on scratch `work/gfx/p176/scratch.gba`, route `tools/routes/name_entry_type_late.txt`
(composer) and `tools/routes/name_alnum_confirm.txt` (confirm dialog), shots read
with vision at 8x NEAREST crops:
1. **slot<8 gate** (`cmp r2,#8` / `bhs` after the slot load at 0x1BD872, skip
   stage+zero when the record slot counter reaches 8): composer pill stayed clean
   (`zoom/pill_f001300_gated.png`), dialog stayed empty at f1700 and f1800
   (`zoom/conf_f001700.png`, `zoom/conf_f001800.png`) against the nohook baseline
   showing "Name: WWWWWWW / Is th" at f1700 (`work/qa/mgba/p176/zoom/nohook_conf_f001700.png`).
   Dead end: the dialog's first glyphs sit at slots 0-7, the gate never fires for them.
2. **zero-store removal** (drop `movs r0,#0` / `strh r0,[r6,#0x12]` at 0x1BD8C0):
   composer clean (`zoom/pill_f001300_v3.png`), dialog still empty at f1700
   (`zoom/conf_f001700_v3.png`). The zero store is not the stall cause.
3. **tail replay** (replace `pop {r7,pc}` + dead `b.w 0x405EA` with
   `ldr r0,[pc,#2]` / `bx r0` / literal `0x080405C6`, replaying the consumer
   continuation 0x405C6-0x405EA that the v1 cave skips): composer clean
   (`zoom/pill_f001300_v4.png`), dialog still empty at f1700
   (`zoom/conf_f001700_v4.png`).
## Root-cause model for the stall (open)
The hooked prologue at 0x405C2 is entered with r1-r6/r12 holding caller state;
the original two-instruction prologue clobbers only r0. The cave clobbers
r0-r7/r12 across it. v1 skips the continuation entirely, v3/v4 run it with
clobbered registers; both stall the dialog typewriter, while nohook (registers
intact) renders. A register-preserving cave (`push {r0-r7, lr}` / matching
`pop.w`) or moving the restage out of the prologue is the next attempt; it was
not landed in this slot.
## Demo bars (surface 2, open)
Typed glyphs (code 8276, fullwidth) stage through the wide branch by DMA and
render clean on the pill at 6 px pitch; the WRAM diff f1200->f1300 shows the
band at 0x20329D9+ filling only when typing lands (`90 97/98 00 00` 4 B rows).
The demo placeholder's bars are NOT in the band (band is zero pre-typing) and
the WRAM diff f1000->f1200 shows no demo staging at all: the bars come from an
init-time charbase/tile path, not the queue consumer. Next attempt: VRAM diff
across scene init to pin the tile table, then compare JP/EN bytes at that tile.
## Ink cap (surface 3, open)
Palette block at VRAM 0x50000C0 (staged once at scene init by the drawer's 0x7590
store from the ROM table at 0x08813610) carries magenta 0x7C1F at indices 3-15.
A source-table remap of index 3 to white staged into VRAM (dump confirmed 0x7FFF)
but the magenta cap row on glyphs did not change: the cap is not palette index 3
of that block. Note the GBA tilemap attr palette base bits reach only entries
0-63, so block 96 is not attr-selectable at all; the cap's real source (OAM or a
charbase-direct path) is unresolved. The remap row was reverted as visually inert.
## Tool notes paid this slot
- `tools/mgba_run.py --poke` writes EWRAM/IWRAM only; palette VRAM pokes raise IndexError.
- CPU write watchpoints never fire on the wide branch's band staging (DMA-fed):
  a 0-hit `--range 0x02032900:512` window alongside a WRAM diff proving the writes
  is the signature of DMA staging, not a broken watchpoint.
- TSV rows are length-locked: a cave edit that changes byte count must extend
  both the zeroed-ROM column and the new-bytes column together.