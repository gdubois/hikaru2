## Pass 185 (2026-12-19): the zero hits were never-armed, not a dead harness; the band writer re-derived as the composer store 0x08042C06 reading per-code ROM art slices

## What happened
The pass 184 addendum (commit 0247790) voided all WP-based writer claims on the v0.8.3 build
state because "the watchpoint harness is dead": every sanity WP returned 0 hits, including one
against queue 0x0202FFB8. This slot root-caused that verdict: **the harness was never dead.**
Every p184 0-hit run was a never-armed watchpoint, and the band writer is now re-derived with
live traces on both ROMs.

## Root cause: `--frames` is the TOTAL run length
`ramwp`/`glyphsrc`/`blitwp` take `--frames` as the total frame count of the run and arm at
`--from`. An invocation like `--from 1200 --frames 300` ends the frame loop at f300 - before
the arm frame - and prints "0 hits" that reads as quiet RAM or a dead attach. Every p184
sanity run had `--frames <= --from` (or `--from` past the route plan end, f1388), so none of
them armed. The "dead harness" conclusion was an argument-semantics artifact, not mGBA
attach, shim version, address/LEN rules, or IWRAM/EWRAM mapping.

## Fix (tools/shared + tools/)
- `mgba_env.check_arm_window` (shared submodule, +22): fails loudly when `--from >= --frames`
  or when the arm frame is past the route plan end, before any ROM is read.
- Wired into all three armed probes: `tools/shared/tools/ramwp.py`, `tools/glyphsrc.py`,
  `tools/blitwp.py`.
- Regression tests: `tests/test_wp_harness.py` - (1) the trap guard fires in all three probes
  (both never-arm shapes); (2) the harness is alive: sanity WP on queue 0x0202FFB8, base ROM +
  type_late, arm f1200 run to f1500, reports hits in both ramwp and glyphsrc.
  `2 passed in 5.86s`.
- Guard unit tests: `tools/shared/tools/tests/test_mgba_env.py` (`16 passed, 1 skipped`).

## Band writer re-derived (v0.8.3 build state = work/p184/scratch.gba, route name_entry_type_late)
All readings below are live WP traces from this slot (queue WPs, band WPs on 0x020329D8:0x40:4,
base-vs-build contrast), not reuses of voided claims. The DMA-direction fact is cited from the
p184 addendum's surviving dma_log re-verification: the band is DMA **source** only
(DMA3 0x020329B8 -> VRAM 0x0600C000 display blit) and never a DMA destination.

1. **Queue / per-code input.** type_late types **W** on the build state (0x8276 = alnum[62],
   fullwidth W); the same route on the base ROM types **hira 0x82CA** (= hira[62]) - same
   frames (f1263-1317), tables byte-identical (first ROM diff at 0xbd26, early code region).
   The build's engine-code stage changed the composer's table/mode path, not the table data.
   Wide-pool store site 0x08040FF8 (lr 0x08040EF1) unchanged; hook cave 0x0816ACB2
   live-verified, remaps wide -> narrow (0x57) after the store. Code sensitivity enters via
   the glyph record: **rec = u32[sp+0x28] = 0x03007DAC** (IWRAM, same slot both builds),
   **P = u32[rec+8]** = per-code ROM art-slice base: W -> 0x0880D1B8, hira 0x82CA ->
   0x087F7B24. P's bytes verified on disk (file offset 0x80D1B8 identical in both ROMs - the
   art-atlas region is unpatched): 2bpp pixel data, nibbles {0,1,2,3}, low nibble = left
   pixel.
2. **Writer (CPU store site).** `0x08042C06 str r0,[r2]` (post-store pc 0x08042C0A) - the
   identical site in base and build; destination cursor chain r12 -> r2 -> r5 advances +4 per
   row word. Call path differs (base lr=0x08041CF3, build lr=0x08042A45 - the build reroutes
   the call; the site itself is unchanged).
3. **Fill.** The window at 0x020329D8 is zero-cleared per burst by fill site
   `0x0800A4D0/D4` (`stm r0!,{r1}`, lr=0x08042C87 - same call site in both builds) before the
   composer writes.
4. **Formula.** Band row word = tone-remapped source pixels from P: source nibble v -> band
   tone nibble in {0,7,8,9} with 0->0, 1->7, 2->8, 3->9 (v+6 for nonzero - the addendum's
   "shape+6 remap"); rows packed as 4-byte LE words. Per-code proof: same writer site, W band
   words 0x97979000/0x98989000/... vs hira band words 0x79000000/0x89007900/0x99908900/... -
   different P -> different art -> different words. This is consistent with the addendum's
   "content matches no verbatim ROM geometry" searches: the band words are a synthesized
   per-code transform, not a verbatim copy of any ROM window.
5. **all-A vs all-W.** The p184 a/w VRAM dumps are identical (dump_a1470 = dump_w1470 etc.) -
   that comparison is void (shared-file contamination across legs, cf. name-entry-doubling.md:
   "the first protocol iteration shared one file across legs"). On the build state, type_late
   IS the all-W leg (8x W); it is fully traced above. The all-A leg: A = alnum[0] (0x8260),
   reachable only at idx 0 (col 0 row 0); no route in the tree walks to idx 0 (distinct's
   press-5 jumps to idx 90). A pixel-level all-A leg needs a new route - flagged for the next
   slot, not fabricated here.

## Disposition
The writer is engine code (the composer's synthesis reading per-code ROM art slices); there is
no data window that can be patched to change band content without touching the shared art
atlas or the composer itself. Per the task clause: **report writer + formula and stop** -
patch design is the next slot's call. No TSV changes; no build; no push.

## Checks
- `python3 -X utf8 -m pytest tests/test_wp_harness.py -q` -> 2 passed.
- `tools/shared`: `python3 -X utf8 -m pytest tools/tests/test_mgba_env.py -q` -> 16 passed,
  1 skipped.
- Live traces this slot: queue WPs (base + scratch, hits from f1263), band WP base-vs-scratch
  contrast, P bytes on disk at 0x80D1B8 in both ROMs, guard firing on `--from 1300
  --frames 200`.