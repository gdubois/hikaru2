## Pass 128 (2026-12-13): the wide-name-art premise is void - the name renders body art at a 14 px pitch, the blit fn and caret are pinned, and the pitch writer stays unpinned

> **Corrected by pass 129 and the §9 addenda.** The "name renders body art at a 14 px
> pitch, fix is advance-only" premise below is void: the pill glyphs are 8 px ink in a
> 16x16 screen box at a 24 px advance, while the composer's narrow Latin art is 4-6 px
> ink at ~7 pitch - a pitch-only 14->7 change fuses illegibly, so the swap needs the art
> change. See docs/re/name-entry-doubling.md §9 addenda 1-4.

## What happened
The narrow-name run (subagent, resumed with the register-dump watchpoint it had
identified as its unblock step) voided its own premise and stopped correctly. The
on-screen name glyphs are the SAME 8x8 4bpp art as body text - the "wide" look is
the 14 px pitch only (vs body ~7 px), proven from column runs of the f1400 shot
(10-px ink blocks incl. shadow at 14-px pitch) and the scene-start VRAM sheet at
0xC000 showing the full W in 8x8 tiles. Nothing in the pipeline scales or swaps
glyph art per code class, so the atlas-repaint half of the plan has nothing to
repaint and must not be built. The fix is advance-only.

## What got pinned (file offsets; full record in docs/re/name-entry-doubling.md §9)
- Blit fn = ROM 0x726C, dispatched through the 0x0201C7A0 28-byte object-record
  family (no direct bl; IWRAM maintenance at 0x4270/0x43EA reads record+0xc).
  Per-object path flag = bit7 of rec[+0xc]*4 + 0x0201C7A0 + 0x7c (read at 0x72A8):
  set -> 0x7358 path (64 B source block + runtime palette remap), clear -> 0x72AE.
  Blit mailbox IO 0x040000D4, VRAM dst 0x06000000+off.
- Scene-start carrier = one contiguous ROM blob, delta 0xF445E0 (VRAM 0xC000+ area;
  verified on three anchors, `contiguous: True`), inside the 0xF447D0 record of
  graphics.md.
- Caret/field write (pill): 0x370F4-0x3710C = x = 0x90 + col*7*2; the 14 pitch is
  synthesized as (col*7)<<1 at 0x37102-0x37106. Narrow caret = drop the
  lsls r1,r1,#1 halfword at 0x37106.

## The blocker (why no patch shipped)
The per-surface 14-pitch writer for the name surfaces (pill, HUD/result/card rows)
is NOT pinned. The +0x11C i16 advance object-field hypothesis is unconfirmed: the
only two EWRAM u16==14-with-line-height sites (0x02030080, 0x020322D8) are
zero-filled by the scene-init memset at f776/777 and never written 14 during entry;
read-watchpoints on the 0x0201C7A0 family show only per-frame table maintenance.
The plate-spec table 0x6C2F00 +8 field (10/10/19/14/11 by cell count) is row
geometry, not pitch. Patching the caret alone would desync caret from text, so no
partial ship (pass-116 ruling: never ship on analysis alone).

## Artifacts committed
- docs/re/name-entry-doubling.md §9 - the pinned facts + blocker + patch shape.
- tools/gfx_carrier_map.py - map|shape|sheet probes; `map` verified the contiguous
  carrier (delta 0xF445E0). The shape search's superset direction is
  ink-subset-of-tile; the earlier inverted variant was void (it matched empty
  tiles and invalidated one search pass). Proof frames under work/gfx/p126b/.

## Gates
No ROM/text/stage change, no tests touched. Entry + log line only; splitstatus
--check green. The bounded follow-up RE (trace the blit caller through the
0x0201C7A0 record table, or resolve the pill printer object pointer and watchpoint
its x field) is the pass-129 candidate; patch shape when found is in §9.
