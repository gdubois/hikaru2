## Pass 143 (2026-12-15): Run 16 - consumer chain pinned fill to producer to queue to measure; pool-data resite is name-scoped but structurally blocked by the verbatim 2-byte copy

Decision D (re-site at the composer output fill) executed as far as a bounded run
allows. The chain is now pinned end to end except fn1's cache-fill site; the
pool-data form of the re-site is name-scoped by construction but cannot produce
the glyph string the consumers parse, for a structural reason stated below. The
fork returns to the user with the chain map for run 17.

**Watch methodology correction (voids one run-15 negative).** `ramwp --from N`
fails to arm: a write watch on 0x0202FFB8 with `--from 1100 --frames 160` reports
0 hits while `--from 0 --frames 1400` reports hits at f1161..f1251 inside that
window. All run-16 watches therefore run `--from 0` and filter frames in post.
Consequence: run 15's "the producer queue proves UNREAD while the pill shows"
(read watch f1150-1350) is VOID. The queue IS read, per press, by pc 0x040D12
and 0x040D32 (lr 0x042E93) - the measure window 0x08040D00-0x08040D90.

**STEP 0 - consumer chain pin.**

- Composer caller 0x08036F80: mode dispatch on the scene mode byte (0 hira /
  1 kata / 2 alnum); each mode block loads its pool base from ONE literal ref
  (0x36FB4 hira, 0x36FE0 kata, 0x3707C alnum), forms the entry pointer
  r1 = pool_base + idx*2 from the cursor bytes (ldrsb [r6,#0x1E] + (ldrsb
  [r6,#0x1F]*15)<<1), and calls the byte-copy helper at 0x00A464 (strb loop,
  pc 0x00A46C observed). Watch: write pc 0x00A46C lr 0x037009 at f1160 (first
  press), slot 0x0202A9AE.
- ROM-wide scan for the LE u32 of each pool address finds EXACTLY ONE literal
  ref each, all inside that caller: the pools have a single reader. A pool-data
  patch is therefore name-scoped by construction; no code patch, no hook.
- Producer 0x08040E90-0x08040FB8: walks the input slot as a BYTE STRING from
  0x0202A9AE (ldrb [r4] at 0x40EBC/0x40EFA/0x40FB0 + class predicate 0x43280;
  NUL test ldrb [r7+r3] at 0x40FF0 terminates). Observed parse rule from the
  base-vs-patched slot bytes: a non-lead byte yields ONE glyph byte (code =
  that byte); the SJIS lead pair yields a 2-byte glyph; 0x00 ends the name.
  Queue {code16,x8,y8} filled per glyph, strh code at 0x40FB8 (hits f1161+
  per press, x stride 0x0E = 14 px wide pitch), queue base 0x0202FFB8 =
  printer+4.
- Measure window 0x08040D12/0x08040D32 reads the queue per press (above).
- bsearch table 0x08688A44 read watch on the name route = 0 hits: fn1's
  cache-miss chain never fires on the name path; fn1 (0x4293C) reads neither
  the input slot nor the queue (no fn1 pc in any read-watch hit list). fn1's
  input is the idx cache at printer+0xF88; the cache-FILL site is not yet
  watchpointed (run 17 item). The chain fill -> producer -> queue -> measure ->
  cache -> fn1 -> writer -> band is therefore reachable from the composer
  fill, modulo that one unwatched link.

**STEP 1 - resite, pool-data form, and the structural blocker.** tools/
pool_remap.py patches every mapped pool entry (111: alnum 87 + 12+12
fullwidth-space entries, NFKC rule) to bytes (A, 0x00) assuming the slot reads
as LE u16. On screen the opposite happens: work/nameremap/r16/latin6.png/
f001270 shows ONE glyph + cursor where base_f1270 shows four (f1320 = confirm
dialog "W-kun"). Slot raw bytes on r16: 57 00 57 00 ...; base: 82 76 82 76 ...
then 00. The copy helper writes TWO bytes per press verbatim from the pool
entry; the string parser consumes ONE byte per non-lead glyph and treats 0x00
as terminator. A fixed 2-byte-per-press copy can therefore never emit a
1-byte-per-press ASCII string: whatever second byte is chosen, it either
terminates the name (0x00) or adds a spurious glyph. Queue on r16: entry 0 =
0x0057, entries 1+ stale - the name is one character long.
The value-conditional remap decision D asks for must therefore be a CODE edit
at the fill: copy length 1 for mapped codes, 2 otherwise, at the shared helper
0x00A464 or at the caller tail 0x36FD4-0x37008. Run 14's hook poisoning covers
trampolines/tables/caves; an in-place window rewrite needs a room audit of the
caller tail plus a bl-caller scan of the helper (how many other callers share
it) before anything is chosen. That audit is run 17's first bounded step.

**Scope check (contract).** Store-site scope is vacuous for a data patch (no
store site touched); reinforced at runtime: read watch on the alnum pool
0x0868823C over the menu route f0-2260 = 0 hits, on top of the static
single-reader proof. No non-name surface can observe the patched bytes.

**STEP 2/3 - staging geometry and proof set: not reached.** The pool-data form
yields a 1-character name, so narrow-leg band geometry (fn1/writer stride and
pitch for w=6) and the clip verdict were never exercised. The unshipped pitch
rows 7321028/225542 remain untested hypotheses.

**Patch rows.** Recorded in work/nameremap/patch_rows.txt under run 16, marked
NOT SHIPPED / superseded by the structural blocker above. No patches/ or stage
TSV writes, per contract.

**Residuals / run 17 map.** (1) Room audit of the caller tail 0x36FD4-0x37008
and bl-caller scan of helper 0x00A464; then the conditional-length edit.
(2) Watchpoint the idx-cache fill (printer+0xF88) per press to close the last
chain link measure -> fn1. (3) With narrow codes in the slot string for real:
the full proof set (latin-6 narrow, kana wide residual, entry/typing field
consistency, save/reload/rank, old-save wide inferred). (4) Kana-wide residual
stands by ruling; old saves keep full-width codes (inferred, not reachable
post-patch).