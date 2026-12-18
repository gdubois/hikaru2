## Pass 171 (2026-12-18): the dialogcode trampoline is reverted and the name-glyph-set-path-uses-the-code-as-its-row-base

## What happened
Two threads ran in this pass. (1) The `code_dialogcode` render-time hook (queue hook that
remapped wide codes to ascii for the name pill) was carried to its end: three cave
variants (v3 trampoline, v4 queue-hook) and two black-box probes proved the hook
mechanism itself is poison on this build - the same class of verdict as pass 141/164
(the mechanism, not the constant, breaks the box/pill). The stage is REVERTED:
`patches/code_dialogcode.tsv` deleted, TSV quarantined to
`docs/re/rejected/code_dialogcode.tsv` with a REJECTED header, `build.py` left at HEAD
(HEAD never carried the row - the working-tree row was uncommitted debris; this pass
completes the cutover). Rebuild after removal is byte-identical to the proven nopatch
build (sha1 `6d9868ce9575a0bc736a1b64f521a0e9da68a878`).
(2) Bug 2 (name renders with the wrong glyph art) forensics went one level deeper on the
printer/set-path chain and on the glyph-record table.

## Revert proof (VRAM-is-not-a-test rule)
Cold boot, `tools/routes/name_entry_type_late.txt`, shots f1500/f1660/f1700:
- pill (f1500): six narrow glyph marks + caret in slot 6 (pass 165 circle-track fix
  intact);
- confirm box (f1660/f1700): "Name:" label + typed name line + typewriter line all
  present (vision read of zoomed crops); the box is NOT empty as it was with the
  trampoline in place (var2 renders the box empty; var2 == build pixel-identical on
  every shared frame, so the trampoline mechanism was the difference).
Suite: `tools/check.py` green, 582 passed / 12 skipped.

## Forensics pinned this pass
- Caller boundary `0x080048E4` decodes clean: glyph record = table(pool `0x0201C7A0`,
  EWRAM) + 28*code; fields u16 +0x16, u16 +0x18, i16 +0x1A, i16 +0x1E; printer =
  `0x0800726C` with (arg0, rec16, rec18, rec1A, [sp]=rec1E, [sp+4]=code).
- Printer `0x0800726C` frame: `[sp+0x84]` = rec1E (first stack word), `[sp+0x88]` =
  code. Per-record flag (bit 7 of byte at `table+rec[0xC]*4+0x7C`) branches to the set
  path `0x08007358` (valid branch-target boundary).
- Set path row staging: copies 63 bytes per row from address `code + 64*row`
  (`[sp+0x58]` holds the CODE, used as a base pointer) into the printer stack, then
  builds descriptors whose src is `sp + 4096*row` - the copy dst and the descriptor src
  disagree across rows (copy advances 63 B/row, descriptor steps 4096 B/row). The wide
  path (flag clear) has the same shape: row src = `code + 4096*row`. In both paths the
  glyph CODE is used as the row-source base address, and rec1E is only loaded for the
  palette remap (`byte + rec1E`), never as the base. This is the "wrong constant" the
  in-flight status predicted, now at instruction level.
- Recipe (a) of pass 166 is INVALID: no `bl` into `0x0800728C` anywhere in the ROM
  (full thumb32 scan); linear decode from `0x0800728D` is garbage => not an instruction
  boundary in this build; the pool word at `0x72C6` is not a pointer.
- A094 chain resolved live: pool `[0xA0AC]` = `0x0201D9B4` (WRAM bank table) -> ROM
  bank table `0x087D6C20`; A094(5) -> `0x087D6C20 + [0x87D6C34]` = `0x087D6C20 + 0x3595C`
  = `0x0880C57C` = the pass-137/139 narrow carrier base, confirmed live. Narrow slice =
  base + code*36 (consumer at `0x405D0`: x8, +code, x4).
- Staged 36 B window at `0x0600C024`: identical across presses (w1 == w2), zero ROM
  content matches, bytes = cursor-ring palette indices => cursor staging re-confirmed;
  the glyph fill is not a CPU-visible write to that window.
- Uniform-paint probe: painting the 'W' slice at `0x0880C57C + 0x57*36` (`0x0800D1B8`,
  36 B of 0xEE) does NOT fill a clean cell on the pill: thin magenta bars plus a diff
  bbox (84,24,233,141) far larger than one glyph cell => the renderer's blit from the
  staged bytes is not a uniform cell blit; geometry still unnamed. Recipe (c) (repaint
  the carrier) stays unreachable until the producer/consumer stride is pinned.
- Live glyph-record table at `0x0201C7A0` is ALL ZEROS at f1500 (rec for 0x57/0x41/0x34
  empty; only rec[0x00] populated: f18=0x7C, f1A=112, f1E=64) while the pill draws six
  marks => the pill's glyph bytes are NOT staged through this record table on this
  screen, or the table is populated per-press elsewhere. The record-table lead and the
  printer-lead do not meet on-screen yet.
- The two agents dispatched mid-pass (NametailRE: static tail; PokeBox: black-box pokes)
  are not live at pass close (no proc entries, no results in status); their slices are
  absorbed here and re-queued below.

## Open bugs (unchanged count, sharper descriptions)
- Bug 2 (name glyph art wrong): root candidate narrowed to "printer/set-path stages row
  glyphs from `code + stride*row` (code as base pointer) instead of a record/slice base,
  and copy-dst vs descriptor-src stride disagree (63 B vs 4096 B)". Not yet proven on
  screen: the record table is zero at the proof frame, so the next slice must first find
  WHERE the pill's staged bytes come from (string producer `0x08040DF0` / record writer
  of +0x1E / per-press staging site).
- Bug 1 (cursor position) and the narrow-name fix (pass 155/165) stay fixed and proven.

## Next slices (queued in status)
1. PokeBox-style black box: POKE flips at f1450 on the staged-band address
   `0x020329B8+0x25` and on `0x0202FFB8` queue code; shot f1500; vision verdict per
   experiment - does pill art follow either?
2. Static: disassemble string producer `0x08040DF0` and the record writer of rec[+0x1E];
   find the per-press staged-glyph writer (WRAM `0x020329B8` band) and its stride rule.
3. Only then name the fix shape: producer stride patch (cave) OR carrier repaint (c) if
   the geometry falls out of the producer decode.