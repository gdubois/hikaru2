## Pass 129 (2026-12-13): the narrow-art swap is blocked - the pill blit reads a code-indexed 64B slice and the vram dump is a static snapshot

## What happened
The narrow-name run set out to swap the pill printer's per-glyph source art to the
composer's narrow variants and re-add the two pitch rows (7321028 0e00 0700;
225542 4900 0940) in one shot. The bounded RE run closed BLOCKED with no ROM, text or
stage change: the swap mechanism cannot be chosen on pinned facts, and the tool the
last two passes leaned on for VRAM forensics turned out to be static. Pass 116's
ruling stands - never ship on analysis alone, and never ship the pitch rows without
legible art. The pitch rows stay unshipped; pass 128's artifacts stay valid.

## What got pinned (disasm, solid)
- Blit fn ROM 0x726C, per-object path flag = bit7 of rec[+0xc]*4+0x0201C7A0+0x7c,
  read at 0x72A8. Set path 0x7358: per glyph i, source = arg5 + i*64 (64 B, 8 bpp),
  byte-wise remap v -> v+base with 0 staying 0, base = [blit_sp+0x84], staged through
  [sp+0x40], then transferred to VRAM. Clear path 0x72AE: pure DMA, src stride 4096,
  dst = 0x60000000+(arg1+arg3)*64 + i*4096. Callers 0x48E4 (arg5 = [rec+0x1E] as i16),
  0x4930 (arg5 = its own arg0), 0x49C4; which one the pill printer uses is unpinned.
- Per-glyph source selection is therefore a code-indexed contiguous slice of the
  buffer arg5 points at - there is no per-glyph pointer table to repoint. Mechanism
  (a) "repoint the source entries" does not exist; its only equivalent is repainting
  the 64 B slice in place, i.e. mechanism (b).
- The composer's narrow Latin atlas is NOT pinned. The rankrec ink-run measurement
  (4-6 px ink, ~7 px pitch, gaps) remains shape evidence only.

## Negative scans (all void as evidence of absence - see tooling fact below)
The on-screen glyph box (face 525252 / ink fff / shadow 7b187b / black, cols 145-152
rows 26-33, plus 25 box offsets) matches no 32 B 4bpp or 64 B 8bpp block with <=6
distinct values under a single value->class function, in the ROM, in the WRAM dump
and in the IWRAM dump. Six identical 64 B blocks at stride 64 in WRAM are UI
checker/panel fills only. The palette base ([blit_sp+0x84]) was not resolved to a
literal this pass (caller-dependent), and the composer atlas's index semantics were
never compared against the pill's +base remap - so (b) is neither confirmed nor
refuted on palette grounds.

## Tooling fact (new, load-bearing)
tools/mgba_run.py `--dump vramfull` returns byte-identical images at f1168, f1200 and
f1400 of tools/routes/name_entry_type.txt even though the scene changes between them
(the typed name lands; the live `--ramdump wram` pair diffs 391 bytes incl. the name
buffer at 0x2A9AC). The vramfull image is a static snapshot, not a per-frame capture:
every VRAM-side probe routed through it is inconclusive, including this pass's
"carrier bytes absent at VRAM 0xC000 at f1400" result and - arguably - pass 126b's
three-tile scene-start verification. `--ramdump wram/iwram` IS live. The OAM dump
holds 22 active entries but no position layout was pinned; the vramfull image's map
region (0x16000-0x20000) reads all-zero despite a rendered UI.

## Addendum (continued probes, same pass)
- Static snapshot re-confirmed in-run: one route run dumped at f1300, f1350 and f1400 -
  all three vramfull images byte-identical, unlike the live `--ramdump wram` (391 B diff
  across runs, above). The snapshot is per-process, not per-frame-timing.
- The palette region is NOT inside the vramfull image (its first 0x200 bytes read zero
  although the frame's colors are live); `--dump palette` IS live (439 nonzero colors at
  f1400). Index->color semantics must therefore be read via `--dump palette`, never from
  the vramfull image.
- Strongest void scan: the on-screen run is six identical glyphs (8 px white ink + magenta
  shadow, pitch 14, cols 145-152 rows 26-35); its 8x8 masks match no 4bpp 8x16 or 8bpp 8x8
  block at ANY byte offset of the static image under all four flips and both polarities.
- The ROM carrier head at delta 0xF445E0 decodes (8 bpp strip) as a gradient/ramp table,
  not glyph art: the code-indexed 64 B slice sits deeper in the blob and its offset rule
  stays unpinned with it.
- Blit tail finished: the remapped 64 B is DMA'd from the stack through mailbox 0x40000D4
  (0x73C2-0x7420), closing the set path's data flow; nothing new repinable fell out.

## Ruled out (stands)
- Pitch-only patch (14 -> 7 without the art swap): fused illegible run with magenta
  shadow bleed on the f1400 shot. Do not retry.
- Repointing a per-glyph pointer table: none exists (code-indexed slice, above).

## Next RE step
Fix or replace the vramfull dump path, or capture arg5 and base live: ramwp read
watchpoints on the blit's source reads, or `--find` against the ROM carrier bytes
(delta 0xF445E0) to locate the runtime copy. Then pin the arg5 buffer provenance and
the +base literal before any repaint or pitch row is considered.

## CORRECTED (pass 130)
The "static snapshot" tooling fact stands only for MID-RUN probes made before the
pass-130 fix: `region_bytes("vramfull")` read mGBA's render-side native buffer,
which is stale between frames and synced only at run end. End-of-run vramfull
probes were live all along (f1200 vs f1400 end dumps differ at 198 byte positions,
f1168 vs f1400 at 298), and the 1300-1400 window probed here is genuinely static
VRAM (idle post-typing), so those specific scans were void for a second reason,
reader or not. Pass 130 switched the reader to the CPU-side 0x18000 region
zero-padded to 0x20000 (live at every frame) and made `--find` scan it; the
"every VRAM-side probe is void" claim above is therefore narrower than written:
pre-fix mid-run probes void, post-fix probes valid. The void scans listed above
stay void as pre-fix artifacts; re-running them on the fixed reader is allowed.