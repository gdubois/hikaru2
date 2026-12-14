## Pass 136 (2026-12-14): run 8 reproduces the blank pair, rules out verbatim ROM slices, and pins the producer fill and the composite writer

User-funded continuation (run 8, after run 7 / pass 135). INTERIM entry -
appended per pin as the trace proceeds (standing instruction: document as you
go). No ROM/text/stage change; the §6 scratch proof is NOT attempted (gated on
both pins resolving with evidence); pitch rows 7321028/225542 stay UNSHIPPED.
Evidence logs in gitignored work/run8/: a_band_full.log (128-WP band watch,
f1160+), band_p56.log (presses 5-6), recbuf.log, recobj.log, memscan.log,
memscan8.log, fn1_body.txt. Probes: tools/glyphsrc.py (run 7) + new
tools/bandbytes.py (staged-band byte extractor + ROM pattern search).

- Pin 2, blank pair REPRODUCED on my own log. Wide SRCBUF watch (128 WP from
  0x020329B8, span ..0x02032BB8) on the distinct-code route: press 4 (f1275,
  wa 0x82ED) fills the slot-3 cell region 0x02032AFC.. with art words
  07900000 08900000 79999000 98988000 89900007 88990008 08990008 (+ shadow
  tail); press 5 (f1311, tsu 0x82C1) writes ONLY zeros plus edge words
  (00000007/8) to the same region - the cell goes blank. Position constant,
  code changed, band changed: code-driven, confirming addendum 6. The clear
  fill (0x0800A4D4, stm from 0xA4CC) zeroes the whole band each press BEFORE
  the art writes, so a blank cell = clear zeros with no art words over them.
- Staged art is NOT a verbatim ROM slice. The wa words were searched in the
  ROM under the 12-permutation set of tools/bandbytes.py (le / reversed /
  nibble-swapped / nibble-stream / column-major / planar, each x forward and
  reverse where it matters): NO match anywhere in the 16 MB cart on either
  press frame. Also absent from
  EWRAM(0x02000000:0x40000) + IWRAM(0x03000000:0x8000) + VRAM(0x06000000:
  0x10000) hexdumps taken at the first (clear-stage) hit - caveat: that
  moment is BEFORE the art read, so an EWRAM-resident decoded copy would only
  show at an art-writer hit; that dump is the next probe. Conclusion so far:
  the band art is DECODED/COMPOSITED at staging time, not copied from a ROM
  offset - addendum 6's "not a verbatim 64-byte ROM-slice copy" stands and is
  now byte-level proven for the wide (pill) art.
- A094 pinned exactly (0x0800A094, disasm): bankbase = u32[0x0201D9B4 +
  (x>>28)*4]; return bankbase + u32[bankbase + (x&0xFFFF)*4]. BUT the runtime
  peek of 0x0201D9B4 at f1167 reads 0x00007D20 (not a valid segment base), so
  the desc/A094 leg is NOT live on the pill staging path as assumed - the
  bank-table leg stays open until a live bankbase is caught.
- code->atlas idx table pinned OFFLINE: bsearch table 0x08688A44, 1224
  entries of (code u16, idx u16): 0x82CA->214, 0x82CB->215, 0x82CC->216,
  0x82ED->249, 0x82C1->205; neighbouring codes stay consecutive (204/205/
  206, 248/249/250), so tsu's idx 205 IS allocated - the blank is an empty
  wide-atlas slice for small kana, not a table gap. Run 7's "idx 62/63/64/
  65/90" are hiragana-mode-table positions (col+row*15 off 0x086880B4), a
  DIFFERENT index space from the atlas idx above; the two spaces reconcile
  only through the untraced source read.
- Function 1 = 0x0804293C (pinned via lr=0x41CF3 = return of the bl at
  0x41CEE; dispatcher class-7 path). Prologue stores args at [sp+0x24]/
  [sp+0x28]; rec fields read ldrsh x@0, y@2, w@4, h@6. Per-cell u16 idx
  CACHE at printer base+0xF88 (cell offset r6 = row*64 + col*2, 32 cols/row);
  cache miss -> bl 0x42CB4 -> strh result. 0x42CB4(base,1) walks the bitmask
  u32[base+8+(i>>5)*4] bit (i%32) for i < 2*count, count = ldrsh[base+2] -
  an occupancy walk, not the bsearch caller (bsearch literal 0x08688A44 has
  exactly one ROM ref, the pool slot at 0x080435FC; its caller disasm is the
  next trace). Writer 0x42BE0-0x42C06: mask table ROM 0x08689DA8 (nibble
  masks 0x000F..0xF000000, 0x7FFF0000...), stack word array at sp+4..,
  conditional adds under the mask, final str r0,[r2] at 0x42C06 (mGBA
  reports pc 0x42C0A post-store - run 7's "0x42C0A" is the post-store pc).
- Record object 0x0201C7E4 (rec+8 artptr field 0x0201C7EC): ZERO writes over
  the whole typing window (recobj.log) - the rec is static during typing, so
  the per-glyph atlas index is NOT carried in the record object; it lives in
  the printer base+0xF88 u16 cache and the fetch queue.
- 0x0201C8BC/0x0201C8CC/0x0201C8DC (stride 0x10) take per-frame strb from
  pc 0x008EE8 with values 0x0E/0x10/0x12 (recbuf.log) - the same writer pc as
  run 7's constant 0x0C refresh at 0x0201C8AC: a per-frame cursor/blink
  refresh family, static per press, ruled out as index carriers.
- Producer fill of the fetch queue PINNED (disasm 0x40E90-0x40EEC): the
  {code16, x8, y8} stride-4 table at printer+4 (cap 0x2f, index check
  cmp r1,#0x2f at 0x40EC2) is filled per glyph as x8 = printer[0xC4] + x
  coord, y8 = printer[0xC6] + y coord (strb [r10,#2]/[r10,#3] at 0x40EDA/
  0x40EE6), r5 = (r5 & 0xFFFF0000) | code16; the queue push is bl 0x43280.
  Fields 0xC4/0xC6 are the x/y bases; pitch/offset (0xCC/0xCE) feed the same
  fill downstream. REFUTED: run 6's atlas-index candidate 0x40EA6-0x40EB4 -
  it is the coordinate-rounding path (round(i16/2): lsl/asr/lsrs/adds/lsls/
  lsrs, OR-ed into r5's high bits, gated on bit1 of the u16 at [sp+4] = a
  half-width flag), NOT an atlas index selection. This corrects addendum 6's
  candidate note explicitly. The same round(i16/2) form appears in function 1's
  prologue (0x4294E-0x42956), i.e. rounding is a geometry op here, not an
  index op.
- Pin 5 (narrow atlas index) stays OPEN: the burst chain above is the
  PRODUCER; the consumer-side tile-index computation (0x40EBC/0x40EFA/
  0x40FB0/0x40FF4 family as labelled by run 6) is still untraced, and no
  body-text-surface comparison run has been cut.
- Pin 2 exact formula: PARTIAL. Pinned: code->atlas idx (bsearch table),
  idx->cell is positional, blank = empty slice for small kana, clear-then-
  write staging, producer fill rule. OPEN: the art-source read (where the
  decoded pixels come from) - next probes: (a) art-writer-hit memory dump
  (hit index beyond the ~128 clear fills per press), (b) disasm around the
  bsearch   pool ref 0x080435FC, (c) live bankbase catch for the 0x0201D9B4
  table. Scratch repaint proof remains gated on both rules.
- Tail pins closing the trace: the bsearch caller is 0x080435CC (push
  {r4-r6,lr}; hi = 0x99<<3 = 1224; round-mid loop (lo+hi+sign)>>1; hit ->
  ldrh [r0,#2] = idx; miss when code > last entry's code or range exhausts) -
  it is the ONLY reader of 0x08688A44 (single ROM ref at the pool slot
  0x080435FC), so code->atlas idx is table-driven and its caller chain is
  the function-1 cache-miss path or a sibling. 0x42CB4 is NOT the source
  read: full body = occupancy gap walk (outer i < 2*count over bitmask
  u32[base+8+(i/32)*4] bit i%32; inner r4 < arg1 tests bits i+r4; both-set
  and both-clear branches jump to 0x42D4E) - it scans free cells, it never
  touches pixel data. 0x43280 (called at 0x40EEC inside the producer) is a
  glyph-CLASS predicate, not a queue push: returns 1 iff ((c+0x7F)&0xFF) <=
  0x1E or ((c+0x20)&0xFF) <= 0x0F, else 0 - a width/kana class flag feeding
  the producer's half-width gate (the bit1 test at 0x40EA0).
- Source-leg blocker, stated precisely: the staged wide art words are not a
  verbatim copy of ANY tested transform of the ROM/atlas data - le
  (==row-major), byte-reversed, nibble-swapped (+rev), interleaved
  column-major (+rev), nibble-stream hi+lo (+rev) and planar bitplane
  streams msb/lsb order x forward/reverse: all 12 permutations search NONE
  in the 16 MB cart on BOTH press frames (f1275 wa-fill, f1311 tsu-blank;
  tools/bandbytes.py over the work/run8 logs).
  Remaining hypotheses, all requiring the art-writer-hit memory dump or a
  codec trace to separate: (a) the wide atlas is COMPRESSED in ROM (codec
  untraced; game 1 had none, this cart unscanned); (b) the source nibbles
  live in a DIFFERENT pixel/palette domain and the writer's stack-word path
  (mask table 0x08689DA8 + conditional adds) remaps them at staging time,
  so no verbatim transform exists by construction; (c) the decoded copy is
  only resident transiently at art-write time (the clear-stage hexdumps
  predate it). Pin 5's consumer-side tile index (what turns {code16,x8,y8}
  + printer fields into an atlas tile) is likewise untraced: the disassembled
  0x40E90-0x40EEC chain is the PRODUCER fill only, and no body-text-surface
  comparison run has been cut, so "where the pill's art selection diverges
  from body's" cannot yet be stated even as a negative.
- Per the run-8 contract (both rules must resolve with evidence to attempt
  the §6 scratch proof), the repaint proof is NOT attempted: pin 2's
  formula stops at code->idx (table pinned) and the blank mechanism (empty
  wide-atlas slice), pin 5 stops at the producer fill + class predicate.
  Pitch rows 7321028/225542 stay UNSHIPPED; no ROM/text/stage change.