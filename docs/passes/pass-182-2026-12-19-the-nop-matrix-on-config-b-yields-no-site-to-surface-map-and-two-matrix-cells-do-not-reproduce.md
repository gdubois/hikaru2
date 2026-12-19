## Pass 182 (2026-12-19): the-nop-matrix-on-config-b-yields-no-site-to-surface-map-and-two-matrix-cells-do-not-reproduce

## What this slot was
Coordinator slice after the pass-181 config matrix: find a dialog-safe configuration that
keeps composer narrow + demo/alnum narrow. Protocol step 1: on a config-B scratch
(row 2 only: 0x405A2 hook + cave2 kept, 0x405C2 reverted to 0620b080), NOP each of the
three static caller sites into the fn region (0x399A8 / 0x39AA4 / 0x39FC2, each a
`bl` into the 0x803D528/540/544 stub cluster, disassembly-verified side-effect-free as
4-byte zero) and run the alnum-confirm tail + late-typing legs.

## The matrix (all runs on work/gfx/p182/scratch_B{base,nop1,nop2,nop3}.gba)
Shots: work/qa/mgba/p182/B<variant>/ (zoom = pill crop, full = 4x frame).

| frame / surface            | base | nop1 | nop2 | nop3 |
|----------------------------|------|------|------|------|
| f1260 demo (type_late)     | empty pill + cursor at head | same | same | same |
| f1320 demo walk            | 4 narrow W + ink cap + cursor | same | not read (identical at alnum/dialog frames) | not read |
| f1301 composer (type_late) | 2 narrow W + ink cap + cursor | same | same | same |
| f1500 alnum pill           | BAR stripe | not read (identical at f1700/f2000) | not read | not read |
| f1700 alnum pill + dialog  | BAR + "Name:" empty | same | same | same |
| f2000 commit               | still dialog, no commit | same | same | same |

No site NOP changes any observed surface at any frame: the NOP matrix yields no
site-to-surface map. Per protocol the slot stops and reports the table.

## Two matrix cells do not reproduce
- **B alnum is BAR, not narrow.** Config B f1500 and f1700 show the uniform bar stripe
  with the cursor after it. The coordinator's own baseline shot
  (work/qa/mgba/scratch_revert_gba_f001500.png, full frame) shows the same stripe; the
  "alnum narrow" read of config B does not reproduce on either run.
- **Composer narrow does not require row 1.** Config B has 0x405C2 reverted, yet the
  late leg f1301 shows two narrow W glyphs (ink cap on top) + cursor - identical across
  all four variants. The "row 1 fixes composer-narrow" attribution is unsupported on
  this route/frames; the pass-174 hook-clean vs nohook-striped A/B needs re-verification
  (its nohook scratch may have reverted more than row 1, or shot different frames).

Cells that do reproduce: B demo walk = narrow W + ink cap (row 2 fixes the demo codes);
B dialog = "Name:" with empty name + commit stall at f2000; and no static caller site
routes through to any of these surfaces at these frames.

## Reading of the empty map
The three static sites call the 0x803D528/540/544 stubs, but none of their NOPs moves a
single observed pixel: either these surfaces enter the consumer fn through callers the
static scan missed (pass 179 already saw caller-scan vs capstone disagree), or through
dynamic dispatch. A site-level gate on these three addresses cannot be the dialog-safe
configuration; the next lever is finding the real callers (e.g. pointer-table or
callback dispatch into the fn region), not patching these stubs.

## Open
- Dialog-safe narrow configuration: open (no gate design landed; TSV untouched).
- Pass-174/181 attribution of composer-narrow to row 1: open, contradicted by config-B
  runs above.
- Alnum BAR under every config observed so far (A/B/C/D): open, own slice.
- Ink cap (magenta top row on narrow glyphs): open, unchanged.