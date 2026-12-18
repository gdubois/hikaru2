## Pass 166 (2026-12-18): the name-glyph-source hunt exhausts static carrier mapping, withdraws the pass-139 art claim, and corrects the fill-dst recipe

Docs + probes only. No ROM, text, stage or test change. Open bug (2) (name glyph source,
round-8 reopen) stays OPEN; this pass replaces its "tile source never moved" stub with
measured facts and one corrected address, withdraws one stale claim, and records the exact
next-run recipe.

## What was probed (shipped build, route `tools/routes/name_alnum_confirm.txt`, presses at f1404/1423/1441/1459/1477/1495)

1. **Static carrier decode is exhausted - no mapping yields latin glyph art.** The narrow
   carrier base recorded in pass 137/139 (`0x0880C57C`, "36 B stride") was decoded under
   four mappings: linear `36*code`, linear `36*(code-0x20)`, 6x6 8bpp rows, and a
   two-level pointer table (`u32` at base+4*code) tried at both `0x0803595C` and
   `0x080C57C`. Every mapping decodes to bars/blocks/garbage for W/A/4/B - no readable
   latin shape under any of them. The carrier table at `0x087D6C20` holds small deltas,
   not absolute bases (entry[0..7] = `0x4A70, 0xE390, 0x1D2D4, 0x32B5C, 0x33B5C, 0x3595C,
   0x37D5C, 0x37D80`); adding them to the obvious bases (`0x08000000`, `0x08F00000`,
   `0x08600000`) still decodes garbage. The A094 pointer chain resolves through a RAM
   table (`0x0201D9B4`), so the runtime base is not recoverable by file-offset guessing.
2. **The pass-139 "art present" claim is WITHDRAWN.** Pass 139 reported "slot 0x41 'A' =
   25 nonzero nibble bytes" as evidence the narrow carrier holds name art. The count
   reproduces exactly (the 36-byte slice at `0x0880C57C + 36*0x41` has 25 nonzero bytes)
   but the count was never a shape check: the slice decodes to vertical bars, not an 'A'.
   The claim was count-only and is retracted; it must not be cited as art evidence again.
3. **The glyph band at 0x0600C400 never receives glyph pixels.** A write watchpoint over
   `0x0600C400:0x80` produced 384 hits across six presses = 64 bytes x 6 presses of
   ZERO-clears only (old=0 new=0), pc `0x08007330` inside a DMA-setup routine
   (r2/r5 = `0x040000D4`, r0/r7/r9 = `0x80000000`, r3 = `0x0000C000`, r8 = `0x00002000`).
   The pass-134 address `0x0600C427` is not the fill dst on this build.
4. **A one-press VRAM diff catches cursor staging, not the glyph fill.** Two `vramfull`
   dumps straddling the first press (f1403 vs f1422, `tools/mgba_run.py --ramdump`)
   differ in exactly 40 bytes: a 36-byte window at `0x0600C024-0x0600C06F` and four
   singleton FB bytes at `0x0600F0E0/0x0600F120` (odd-nibble pattern = cursor move).
   The 36-byte window decoded under both candidate geometries (4-byte-stride 8 px rows,
   3-byte-stride 6x12 rows) reads as cursor-like fragments - right block rows 0-6 with
   pad indices 0x97/0x98/0x89, single left pixel rows 8-14, right block rows 15-18 -
   not a 'W' shape, under either geometry. So press 1's glyph pixels either land
   outside the f1403-f1422 window (fill deferred past f1422) or reach the FB only via a
   DMA whose dst the window misses; the 0x0600C024 window is cursor/decoration staging,
   and the pass-134 band address is still unconfirmed as the glyph fill dst.
5. **The fill is a DMA write, and neither the dst nor the mailbox is CPU-watchable.**
   A CPU write watchpoint on `0x0600C024` gets 0 hits (the diff proves bytes land there),
   and a CPU write watchpoint on the DMA3 SRC register `0x040000D4` also gets 0 hits -
   on this mGBA build the watchpoint does not fire for the mailbox programming either.
   Combined with pass 161 (read watchpoints are blind to cart reads), every probe class
   that could read the source window is blind; the routine around `0x0800728D` carries a
   literal pool inside its body (`0x080072C6-0x080072D2`) which desyncs linear
   disassembly past `0x080072F8`, so the src addend is not recoverable from the pinned
   boundary alone.

## Verdict and next-run recipe (ordered by cost)

- (a) **Disassemble past the pool from a caller boundary**: pin the function head that
  calls into `0x0800728D` (a `bl` target is a known-good boundary, unlike mid-body), and
  read the DMA3 src addend off the register flow before the pool at `0x080072C6`.
- (b) **Measure the staged slice per press, with a corrected window**: diff `vramfull`
  dumps over press -> press+30 frames (the fill may land after the press frame), repeated
  per press, and subtract the cursor move by also diffing consecutive post-fill windows
  (fill -> fill+18). A window that decodes to neither glyph art nor cursor fragments
  (item 4's failure mode) is misaligned - re-derive the stride from a window that does.
  This is ANALYSIS only - under "VRAM is not a test" it never closes the bug; closure
  still needs the cold-boot route + per-step frames + vision read of the pill and the
  dialog name line.
- (c) **Geometry decides the fix shape**: once the staged slice geometry (item 4) and the
  body-tile geometry are compared, the fix is either a build-time repaint of the staged
  blob (if the geometry matches the body font's cell) or a repoint of the stage source
  pointer (if it does not). Both are gfx-stage edits with the usual drift/write-range
  asserts; neither is reachable before (a) or (b) names the source.

## Suite

`python3 -X utf8 tools/check.py` green at commit time (docs-only pass; no test surface
changed).