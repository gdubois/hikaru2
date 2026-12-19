## Pass 174 (2026-12-18): the-name-pill-restages-narrow-ascii-at-six-p-pitch

## What broke

Typed ASCII in the name-entry pill rendered as striped bars. The queue consumer's
narrow path (0x405C2) handed the carrier slice to the stager at 0x422C4, which
lands the 6x12 2bpp art in the drawer band at 0x020329B8 as 3 B/row; the pill
drawer's DMA3 (0x72E4-0x7340) consumes the band as 8 B rows (the wide-kana
8x8 8bpp format), so every DMA row straddled two glyph rows. Wide kana (code
> 0xFF) stage 8 B rows and render clean; only narrow ASCII striped.

## The surgery

`patches/code_pillnarrow.tsv`, two rows:

- 0x405C2 (4 B): the narrow-path prologue (`0620 b080` = `movs r0, #6` /
  `strh r0, [r6, #4]`) is replaced by a thumb `bl` (7df145f9) to the cave.
- 0x1BD850 (122 B, was zeroed ROM): the cave self-stages the narrow glyph:
  writes the narrow record header (w=6, h=12), calls the carrier resolver
  0x0800A094 with param 5, then bit-spreads the 36 B slice (6 px x 12 rows,
  2 px/byte, low nibble left) into band + slot*64 as 16 rows x 4 B - two
  halfword stores per source row, px6-7 padded 0 - the row layout the drawer
  DMA consumes, at 6 px pitch. Ends by branching back to the consumer
  continuation 0x405EA. Art source, drawer, OAM and the wide (kana) path are
  untouched.

Generator: `work/gfx/p174/mkcave.py` (scratch-only; keystone mis-assembles
thumb push/pop reglists and Bcc with an addr, so those three lines are
hand-encoded and the cave is re-disassembled and asserted before the TSV is
written).

## Rendered-text proof (cold-boot routes, per-step shots, vision read)

Scratch: `tools/gfx_scratch.py work/gfx/p174/scratch.gba` (full pipeline) +
the two TSV rows. Route `tools/routes/name_entry_type_late.txt`, shots at
press+1: `work/qa/mgba/p174/pipeline/scratch_gba_f001{1265,1283,1301,1319,
1337,1355,1373,1391,1420}.png`. Vision read of every shot: pill fills with
readable narrow glyphs at 6 px pitch, cursor circle riding the write head,
six slots occupied by f1373, OK lit by f1420; no bars, no clipping at every
step. Glyph style matches the dialog body / keyboard label face (same shot
set's keyboard labels and the commit-run dialog line show the same narrow
sans). Corroborating run on JP base + patch: `work/qa/mgba/p174/alnum40/`
(f1580): pill "WWW" + cursor, dialog line in the same narrow face.

## Regression guard

`tests/test_name_pillnarrow.py`: pins both TSV rows (offsets, old-byte drift
against the base ROM, 4 B hook / 122 B cave run), decodes the hook as a thumb
bl into the cave, and decodes the cave to its contract: record header, param-5
resolver call, band base 0x020329B8 + slot*64, two halfword stores per row
with +4/+3 strides, 36 B row-loop end with the back-edge to 0x81BD87C, record
mirror store, tail branch to 0x405EA. A rebuild without the patch, or a
drifted cave, fails here.

## Open

The name_commit OK/confirm tail does not open the confirm dialog inside the
route's timing on any scratch build - the unpatched pipeline scratch and a
JP-base+patch scratch both sit on the title card at f1500, and the patched
pipeline reaches entry but the OK focus never takes - so no committed-name
shot exists yet; the commit/SRAM path is byte-untouched by this patch (hook =
4 B narrow prologue, cave unused elsewhere, wide path identical), and same-key
press suppression in the keyboard is pre-existing behaviour, not this patch.

## Integration (coordinator, 2026-12-18/19)

- Build from the integrated tree: `build.py` green - 40 gfx stages (the new
  `patches/code_pillnarrow.tsv` row registered), build sha1
  `de89a3f7b2f2edf6a1567c45dd0171bd9d5edbb2`.
- Full suite on the built ROM: `tools/check.py` 585 passed, 12 skipped.
- `docs/text-index.md` regenerated from the TSV (the stale duplicate
  `## shipped (18)` header dropped by the generator); the regenerated view is
  what ships.
- Vision gate re-driven on the current build over the whole inventory
  (`tools/vision_qa.py drive` + session-judge `record`), verdicts below.