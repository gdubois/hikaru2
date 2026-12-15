## Pass 145 (2026-12-15): run 18 verdict - the idx cache is the producer queue and the queue-level code16 remap renders narrow on the pill with the no-op gate green

> **SUPERSEDED IN PART (run 19, pass-146):** this entry's residual framing - "by
> design the queue-level form leaves the dialog/save source (confirmed buffer)
> WIDE; whether the dialog line renders from the buffer or the queue is the open
> question" - is VOID in its dialog half: on the doubling-patched scratch the
> confirm dialog's name line renders NARROW on the UNPOKED ROM too (pixel-identical
> base-vs-patched at f1460), i.e. the English dialog name field was already narrow
> and is not a queue consumer at draw time. Pill narrow + dialog narrow =
> consistent; no second hook needed. What stands: the queue-level form itself, the
> no-op gate, kana wide, and the save side (confirmed buffer) untouched/wide.

Run 18 closed the last open link of the name-pill chain and chose the remap form on
evidence, then gated and proved it on a scratch ROM (`work/nameremap/r18/`).

**STEP 0 - the fill site is the producer, and the "idx cache" is the queue.** The
region fn1 0x0804293C / writer 0x08042BE0 read (printer instance 0x0202F030 + 0xF88 =
0x0202FFB8) is written per press by the producer 0x08040DF0's tail `strh r1,[r0]` at
0x08040FB8 (ramwp write-watch, `--from 0`: 6 hits on a 6-press route, pc 040FB8, plus
2 memcpy hits pc 00A4D4). No other writer exists ROM-side for the window; the measure
window 0x08040D00 consumes the same records. Therefore idx-cache <- queue code16, and
the queue-level remap is the viable form (STEP 1 first branch): buffer and save stay
WIDE (zero save-side change; old saves render narrow through the same chain).

**The hook carrier.** The producer has no BL caller ROM-wide; it is reached only through
the printer dispatcher 0x08043234's kind-1 leg `bl 0x08040DF0` at 0x08043254 (site shape
pinned by dis_dispatch). The hook is a BL-target swap there into a free-space cave
(tools/queue_hook.py): tail-call the producer with r0=r2, carry its return flag through
a verified-free scratch word at 0x0202A9E0 (base+0x38, the relocated confirmed-copy
window - the live input slots are base+0x06..0x0D, NOT +0x38), then walk the 6 queue
records (stride 2, range 12 bytes - a wider walk would match stray codes in adjacent
EWRAM) against the 111-code table and rewrite hits in place to the ASCII code.

**Two cave mechanics pinned the hard way (both bisected on hardware):**
1. *Thumb BL range is +/-2MB, not +/-32MB.* Keystone's bl to the old 14.5MB-away cave
   emitted hw2 bits[15:14]=11 (0xD10A/0x0AD1), an undefined-instruction form the GBA
   CPU traps on: every patched run froze at the first SITE exec (f715) with the cave
   never entered. The game's own valid samples pin the form: hw1 = 0xF000 | (S<<10) |
   imm10, hw2 = 0xF800 | imm11; keystone's short-range encodings are byte-correct
   (fd f7 cc fd). The code cave must sit within +/-2MB of the site.
2. *Zero-run cave starts must be word-aligned.* The 395B all-zero run at 0x0816AC85
   (0 literal refs, FF-pad before) starts ODD: an odd-aligned cave straddles a halfword
   (the CPU fetches 0x0816AC84, whose low byte is the FF pad) and executes garbage -
   the bx-lr probe froze to the title screen. Even 0x0816AC86 runs but is 2-mod-4, so
   the ldr-literal pool at CAVE+align(len,4) landed misaligned, the word-index imms
   truncated, and every pool ldr pointed mid-code - the real-table build rendered
   pixel-identical to base while the walk read a garbage queue pointer (0 SCRATCH
   stores, 0 cave strh). The 842B run at 0x081BDA04 is pointer-referenced
   (0x087D7CC8/CCC) - dead like the 0x08098F4C bisect hang. Final cave: 0x0816AC88
   (4-aligned, 390B zero, 0 refs); table at 0x08E2246C (freespace region, proven inert
   by the regiononly build), reached by ldr-literal so proximity is not needed.
   cave_build now asserts pool word-alignment and exact ldr imm targets.

**Gate and proof (scratch ROM = Japan base, 3-slot name cap - the doubling patch is
NOT in this scratch, so 6 glyphs are out of scope here):**
- Zeroed-table no-op: pixel-identical to base at f1400 (crop compare) AND queue-write
  pattern identical to base (6x 040FB8 + 2x 00A4D4) - the walk runs and changes nothing.
- Real table (78 pairs after dedup; 34 duplicate fullwidth-space rows removed): pill
  band renders NARROW body-font glyphs (f1400 diff vs base = pill band (145,26)-(185,36)
  only); cave in-place strh observed on the queue watch (4x pc 16ACAA on top of the 6
  producer strh); flow intact (no freeze, cursor correct, no truncation).
- Kana route (name_entry.txt): pixel-identical to base - kana stays wide by ruling.
- Residual: the commit-dialog / save-reload / rank-record legs were NOT observed - the
  name_commit6 route never reaches the dialog inside 2400 frames on this scratch
  (f1900-f2250 = mode menu), and the rank record is pixel-identical to base with no
  save present (no collateral). By design the queue-level form leaves the dialog/save
  source (confirmed buffer) WIDE; whether the dialog line renders from the buffer or
  the queue is the open question for a doubling-patched scratch ROM.

**Verdict: the queue-level code16 remap (tools/queue_hook.py) is the form.** Entry-pill
proof green, no-op gate green, kana wide, no collateral. Not shipped: the dialog/save/
rank legs and the 6-glyph scope still need a doubling-patched scratch ROM before any
build/ship.