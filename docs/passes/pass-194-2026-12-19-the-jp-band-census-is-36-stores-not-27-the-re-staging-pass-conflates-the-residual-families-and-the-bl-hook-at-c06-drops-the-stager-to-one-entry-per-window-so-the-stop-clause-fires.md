## Pass 194 (2026-12-19): the JP band census is 36 stores not 27, the re-staging pass conflates the residual families, and the bl hook at c06 drops the stager to one entry per window, so the stop clause fires

## What this pass was
The defect-2 retarget slot (GlyphRetarget): repair the census, attribute the residual
families on the corrected sample, and only then author the name-row cave. It stopped
under the strict stop clause with two named missing measurements; no cave shipped.

## What was established
1. **The census is 36, not 27.** `work/p192/jp2_glyphsrc.log` holds 68 HIT blocks: 32
   zero-fill stores at `pc=0800A4D4` plus 36 composite-writer stores at `pc=08042C0A`.
   `sim_chain.py`'s register regex silently dropped 9 of the 36 (a register-line format
   variant), so pass 193's "15/27" base and both residual families were computed on an
   incomplete sample. The 36 split per glyph into a 24-store initial pass (offsets
   4..28, 36..80, 96..112) and a 12-store re-staging pass in the same frame f=1167
   (offsets 36-60 + 96-112 re-written). The "additive-fire family" offsets 36/44/60 sit
   inside the re-staging range where native `old` dst is already non-zero or re-written
   identically, and the "mask-edge" offsets 96/100/104/108 likewise: the families
   conflate first-fire and re-fire stores, so no mask-index / old-gate permutation can
   converge the wrong sample. Mid-run, with the slot regex loosened, the chain did replay
   all 36 JP stores bit-exact (pack from the rec/P window, `maskA[s44] & maskB[sl]`,
   per-nibble tone `v = 3*rec[0x12]+6`, additive store; pixel model
   `p = j - s44`, `byte = P + stride*g + (p>>1)`, low-nibble-left) against native output
   on both the JP and EN routes - but the first-fire/re-fire split was never re-derived,
   so the rule governing re-fire stores is unpinned and a cave on it would be unsafe.
2. **The hook is the blocker, not the synthesis.** On EN scratch builds the 4-byte `bl`
   over the stager inner-loop pair at `0x08042C06` silences the name-screen run: wide
   IWRAM sweep `0x03007000:0x1000:4` over f1100-1350 with `--pc-show 0x0804294C` gives
   x21 stores nocave vs x1 hooked; the band window `0x020329D8:0x80:4` reads zero at
   f1300 and the pills render empty (shots `work/qa/mgba/p194/{stub1shot,nocaveshot,basejp}/`).
   A tail-only stub keeps x21 (tail bytes harmless); `hookonly2` (different stub target)
   breaks identically, so the bl bytes at c06 themselves are the cause. Read-watchpoint on
   `0x08042C06:16` over f0-400 = 0 hits; no static u32 refs into `0x08042B00-D000`; both
   builds reach the name screen at the same frames. Boot-checksum / code-read-as-data /
   literal-table / DMA theories die on those facts. The discriminating measurement - the
   single hooked-build stager entry's frame/caller-lr/sp depth vs nocave's first entry -
   was not captured (detail hits consumed by hot PCs when the budget cut).

## Coordinator ruling on the landed draft
The slot left `patches/code_namerow.tsv` + its `build.py` stage row +
`tests/test_code_namerow.py` in the worktree. The hook that stage wires is known-broken
(x21 -> x1), so the stage must not sit in the shipped set: the row was removed from
`GFX_STAGES` and the TSV + test quarantined to `work/p194/drafts/` pending a hook
mechanism resolution. The reusable halves land: `tools/sim_chain.py` (chain simulator,
36-store census harness), `tools/tasm.py` (mini thumb assembler used by the cave
author), `tools/mk_namerow_cave.py` (cave author), `tools/glyphsrc.py --pc-show` (exact
per-pc count line; the top-12 table hides rare pcs under hot noise) with its two
two-run tests in `tests/test_wp_harness.py`.

## Why no further permutation is warranted
Both missing measurements are named and cheap: (1) the corrected census at 36 with the
register lines repaired or the regex loosened, families re-split by initial vs re-staging
offset ranges, mask/gate hypotheses re-tested on the corrected sample; (2) the hooked-
build stager entry trace that discriminates "caller path differs" from "loop exits
early". Permuting sim hypotheses on a wrong sample cannot converge; permuting hook
theories without the entry trace is unbounded.

## Next
Slot 2 (named gates): corrected census + family re-split; `--pc-only` landed in
`tools/glyphsrc.py` and the entry trace captured; cave authoring and on-screen proof
gated on corrected-denominator convergence AND a working hook mechanism - the current
hook kills the stager, so a cave built on it cannot be proven on-screen.

Entry: this file.