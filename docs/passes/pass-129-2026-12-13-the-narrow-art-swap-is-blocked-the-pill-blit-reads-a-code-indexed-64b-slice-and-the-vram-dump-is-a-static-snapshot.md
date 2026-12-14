## Pass 129 (2026-12-13): the narrow-art swap is blocked - the pill blit reads a code-indexed 64B slice and the vram dump is a static snapshot

> **Corrected by pass 130.** The "vram dump is a static snapshot" premise below is a
> tooling artifact: `--dump vramfull` read mGBA's render-side native image (stale
> mid-run, synced only at run end). It now returns the CPU-side 0x18000 region
> zero-padded to 0x20000, live at every frame; the end-of-run probes were always live.
> See docs/passes/pass-130-2026-12-14-the-vramfull-dump-read-mgba-s-render-side-buffer-stale-mid-run-now-cpu-side-and-live.md.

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

## Addendum 2 (post-pass-130 live-reader re-run, same pass)
- The void scans were re-run on the fixed CPU-side reader: a fresh f1400 dump is
  byte-identical to the pre-fix dump's native head (the fix confirmed), and the
  class-value scan (on-screen glyph classes ink/shadow/black against an arbitrary
  constant face value, ink != face) now hits NOTHING at any byte offset under all
  four flips and seven glyph-unit windows (x144-192) for 4bpp 8x8, 4bpp 8x16,
  4bpp 16x8 and 8bpp 8x8. The pill glyph has no tile-data representation in VRAM
  0x0-0x18000 in any standard family; the negative is reader-independent now.
- The first "16x8 hit" at 0xC9A6 was a scan-condition bug (it allowed the face
  value at ink positions): the tile there is face-filled with a single 8-row.
  Void; recorded so it is not rediscovered.
- Copy rule pinned: VRAM 0x400+ is a verbatim copy of the ROM blob at 0xF445E0 at
  delta 0 (394 stride-16 64 B windows in the live dump); the blob head decodes as
  a ramp/palette-like table, consistent with the addendum above.
- Blob slices 0..23 (64 B) are all distinct: six identical on-screen glyphs cannot
  be six distinct ordinal slices of one arg5; the caller must repoint arg5 per
  glyph (code-indexed), consistent with the set-path disasm.
- No constant byte-diff (dst = src + b) match exists between blob slice 0 and any
  VRAM offset: the base/src pairing is not discoverable by byte-diff.
- OAM at f1400 holds exactly one OBJ in the pill row (obj4 y=24 x=186 attr2=0x2000):
  the run glyphs are BG-rendered, not OBJ.
- Live typing diff = tile region 0xC0CB-0xD85C + map 0x17B13-0x17B7A (dialog rows);
  the pill's dst tile stays unidentifiable by any scan.
- Name-buffer codes at wram 0x2A9AC: 0xCA82 x4, then an 0x8200/0xCA82 tail.
- Blit statics reconfirmed by disasm in this segment: set path src = arg5 + i*64,
  byte-wise remap (0 passthrough, else +base from [blit_sp+0x84]), staged at
  [sp+0x40], DMA template u32s {0x040000B0, 0x040000BC, 0x040000C8, 0x040000D4}
  at 0x0807F0C0, mailbox busy-wait 0x40000D4+8, dst from (arg1+arg3+i)*64 at
  0x73D4-0x73D8; a vectorized whole-ROM Thumb BL scan finds no direct call to
  0x726C (indirect dispatch via the record family).
- Still unpinned (the blockers): arg5 provenance / the code->slice offset rule in
  the carrier blob; the +base literal; the composer's narrow-atlas location and its
  index semantics vs the +base remap. Mechanism (a) does not exist and (b) cannot
  be specified on-screen without those. Blocked again; zero ROM/text/stage change;
  the pitch rows stay unshipped.
## Addendum 3 (2026-12-14): the carrier IS resident, at VRAM 0x600 not delta 0; the glyph has no VRAM tile at all
Corrected reader geometry, pinned by two dumps:
- The `vram` attribute and `vramfull` return byte-identical 0x18000 (p132 file ==
  p133[:0x18000]); the region base is VRAM 0x06000400, palette EXCLUDED from the
  vram object. So vramfull[o] = VRAM[0x06000400+o]; the "zero palette at 0x0"
  and "olive fill at 0x200" of addendum 2 are the map screens, not the palette.
  Every addendum-2 offset label was shifted +0x400 from true VRAM (their tile
  region "0xC0CB-0xD85C" = VRAM 0xC4CB-0xDC5C). The scans ran on the right
  bytes under wrong labels; the copy-rule and family conclusions below are
  re-derived here on correct labels.
- Palette region (separate read) is live and identical at f1000 and f1400:
  gray82 = BG idx 66/82, OBJ idx 10/244; white = idx 0.
- Carrier residency, re-scanned window-wise on the corrected buffer: blob slices
  8..29+ appear at vramfull 0x200,0x240,...,0x3c0 then 0x440,... stride 64,
  i.e. VRAM 0x06000600+ holds a contiguous stride-64 copy starting at blob
  slice 8 (slice 16's slot unmatched; slice 0-7 absent). Addendum 2's "VRAM
  0x400+ delta-0 verbatim copy, 394 stride-16 windows" was a ramp self-similarity
  artifact of the blob head (the head decodes as a ramp/palette-like table), not
  a copy at 0x400: the true copy base is slice 8 at VRAM 0x600, delta +0x200
  from the vramfull window, +0x600 from VRAM 0.
- On-screen pill glyph geometry, re-measured from the f1400 shot character grid:
  glyph unit = 16x16 screen box (ink 13x12, y25-36), advance 24 px, first glyph
  x141 (x141/165/189 for the three blobs), face = exact (82,82,82). The old
  x144-192/y24-31 windows never covered the run.
- Face-set class scan re-run on the corrected buffer with exact-gray face masks,
  full-tile windows on the measured boxes, all of 4bpp/8bpp x 8x8/8x16/16x8/
  16x16, both flips, BG face {66,82} / OBJ face {10,244}, plus a x2-downscaled
  8x8-art variant (scaled-OBJ hypothesis): ZERO hits. The only matches are
  ambiguous 1:1 8bpp 8x8 sub-window partials at (187,25), which do not reproduce
  the glyph. Conclusion stands and is now reader- and mask-correct: the pill's
  typed glyphs have no tile-data representation in VRAM 0x800-0x18000 at f1400
  in any standard family, scaled or not. With the OAM fact above (one OBJ in the
  pill row, glyphs BG-rendered) and the carrier resident at 0x600 (below the
  tile region, unreachable by tile fetch), the blit's per-frame dst for the
  glyphs is unidentified by any VRAM scan: the dst formula (arg1+arg3+i)*64 must
  land outside the tile region or the glyph pixels are synthesized by a path
  outside tile fetch. Unresolved.
- Pitch field check: on-screen advance is 24 px, not the 14 of template+8
  (0x6FB5C4 = 0x000E): the pitch row 7321028 (template+8 0e00->0700) does not
  target the on-screen advance field of the pill run. Another independent reason
  the pitch rows stay unshipped without art and advance facts.
- Still unpinned (the blockers, unchanged plus one): arg5 provenance /
  code->slice rule in the carrier; the +base literal; the composer narrow-atlas
  location and index semantics; and now the glyph dst/rendering path identity.
  Mechanism (a) unspecifiable, (b) unplaceable. Blocked, again; zero
  ROM/text/stage change; pitch rows unshipped.

## Addendum 4 (2026-12-14): the watchpoint trace pins the writer, the reader and the blit internals; the caller-side slice rule stays the blocker
- Tooling fact first: ramwp watchpoints DO fire on IO (read WP on 0x4000130:
  1228 hits with PC) and on EWRAM (write WP on 0x0202A9AE: hits with PC); they
  are silent on VRAM reads (0x06000600: 0 hits), so VRAM read-side tracing is
  impossible on this shim. The earlier "WP mechanism dead" reading was two
  self-inflicted errors: the address was in the wrong space (0x2002xxxx is BIOS
  space; EWRAM is 0x02000000+) and over-arming saturates (grammar ARM:LEN:STEP
  = LEN watchpoints spaced STEP; 44 armed -> only ~4 addresses ever report).
- Writer of the name-buffer pair (base 0x0202A9A8): scene-init blank fill at
  f775, pc 0x07E040/0x07B014 (lr 0x07D70F, byte loops off 0x081C28/0x08128C)
  seeds slots with 0x81/0x83; the counter slot +4 (0x2A9AC) ticks every frame at
  pc 0x037132/0x03713E; typed chars land via the byte-copy loop ROM
  0x00A460-0x00A46C, lr 0x036FDD (chars 1-3 -> 0x2A9AE/B0/B2 at f1166/1184/1202)
  and lr 0x036F31 (overflow char -> 0x2A9B8 at f1238, value 0xCA). On this route
  all six composer presses land as codes 0x82 x4 + 0xCA, so run glyph identity
  cannot separate positional from code-indexed slicing on-screen with this route.
- Reader (the pill printer's fetch): per-frame read bursts at pc
  0x040EBC/0x040EFA/0x040FB0/0x040FF4 (lr 0x043259/0x040EF1) plus 0x043286 inside
  the width helper 0x43280: walks the name-buffer codes and builds a per-glyph
  record {code16, x8, y8} at printer+4, stride 4, cap 0x2f. Printer fields:
  +0xC4 x-base byte, +0xC6 y-base byte, +0xC8 width-mul halfword, +0xCC pitch
  halfword (the template+8 copy), +0xCE y halved. Width helper 0x43280: a
  2-byte code iff ((b+0x7f)&0xFF) <= 0x1e or ((b+0x20)&0xFF) <= 0xf. The
  layout-fn family 0x40DF0-0x40EA0 contains no dispatch bl: dispatch stays
  indirect (addendum 2 holds).
- Blit 0x726C internals, disassembled end to end: record slot = the 28 B object
  record at 0x0201C7A0 + idx*28, idx from the search (bl 0x79618) of arg0-12;
  path flag = bit 7 of rec[rec[+0xc]*4+0x7c]. Set path 0x7358 requires nonzero
  [sp+0x84] (the base): per-glyph i loop (i = 0..arg2-1): source bytes read from
  [sp+0x58] + i*64, remapped byte+base into a stack tile, DMA'd 64 B to
  0x06000000 + (arg1+arg3+i)*64. Clear path = bulk DMA of the [sp+0x58] buffer
  to VRAM. So the 64 B block index is POSITIONAL inside the blit call; any
  code-indexing must live caller-side (the src base handed per call), which
  keeps the caller the blocker.
- Blockers unchanged: the caller's src-base / code->slice rule, the +base
  literal, the composer narrow-atlas location and index semantics, and the
  glyph dst/render path identity (the set path's dst formula is now disassembled
  but its arg1/arg3 values are live and unpinned). Mechanism (a)/(b) still
  unspecifiable. Blocked; zero ROM/text/stage change; pitch rows unshipped.
