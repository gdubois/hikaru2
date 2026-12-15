## Pass 148 (2026-12-15): the queue hook ships as build stage 36, and the stage-TSV off field is decimal

## What happened
Run 20 closed the last residual (pass-147): the file-select/LOAD name line renders
NARROW on base and patched alike (pixel-identical f2400/f2600/f7500), the rank-record
screen has no player-name field (leg void), no known residuals remain. The feature is
proven end-to-end but was still a scratch-ROM poke set - the coordinator wired it into
the build pipeline so a normal `build.py` run ships it.

## The wiring
- `tools/queue_hook.py` gains a `tsv` subcommand: it emits the three (off, old, new)
  rows of the hook - site BL swap at 0x08043254, cave at 0x0816AC88, table at
  0x08E2246C - computed from the base ROM, with the cave/table old bytes asserted
  zero-run (a region that stops being zero fails at generation, not at build).
- `patches/code_queuehook.tsv` is generated (`tools/queue_hook.py tsv`, header comment
  in the file says so) and appended to `build.py` GFX_STAGES as stage 36, last: every
  prior stage is drift-proven not to touch the three regions (the run-19 English-ROM
  check saw them zero after the full pipeline).
- GOTCHA (paid for once): `build.py apply_tsv` parses the off field with `int()` =
  DECIMAL - every existing stage TSV is decimal. The first generation emitted `%X`
  offsets, so the site row's "43254" parsed as decimal 43254 = 0xA8F6 and the drift
  assert fired (`gfx label drift at 0xa8f6`). The instrumented re-run naming the stage
  is what pinned it (a bare repro read the post-textins ROM from disk and disagreed
  about the first drift offset - the on-disk build ROM is post-textins only, and the
  stage name was the missing variable). Emission is `%d` now, with the reason in a
  comment at the emit site.

## Verification
- Build green: `build/Hikaru no Go 2 (English).gba` sha1
  `9be01992e635c97fae85ff530481423755f5fcbc`, 36 stages.
- Hook bytes in the build: site 0x43254 = `27f118fd` (BL into the cave, was
  `fdf7ccfd`), cave run non-zero from 0x16AC88, table = 78 (wide16, ascii16) pairs +
  zero sentinel at 0xE2246C.
- Proof carried from runs 18-20 (pass-145/146/147): entry pill six narrow glyphs +
  cursor, no truncation; confirm-dialog name line natively narrow (base == patched);
  file-select/LOAD narrow on both; kana wide; f1 halfword overflow guard identical;
  save side WIDE and old saves render narrow through the same chain; no-op gate green
  twice; `r15.sav` boots clean.
- Smoke: `tools/smoke.py --smoke` ok (final frame has content).
- Battery: 26 rows shot against the JP base; drift confined to the two rows that render
  the player name - name_entry 5126->5098 px (same bbox x[15,226] y[26,138], the
  pill/caret band), survival_course 5261->4299 px (name right edge x 230->183); both
  re-pinned with --update-baseline; kana 46 shots counts match tools/qa_kana.tsv.
- NOT SHIPPED as a release: the BPS and the GitHub release wait for the user's go.