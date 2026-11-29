## Pass 86 (2026-11-29): the JP glyph tails in the Campaign pad tiles are blanked (five pixels, two tiles)

Closes the pass-69 debt ("one stray JP px at card x7"). It was **5 px in two pad tiles**, one in
each of two adjacent mode-entry card-label records.

## What the pixels were
Each mode-entry card carries its mode name as a tilted white label over the card photo: an HG01
map plus the adjacent HG04 atlas (the HG04 header's u16 counts **64-byte blocks**, so `blocks=8`
is 16 4bpp tiles / 512 B). The plate stage (`tools/gfx_hg04plate.py`,
`patches/gfx_mode_cards.tsv`) repaints only the band the English word needs; the JP words were
longer, and their **stroke tails survive in the pad tiles just outside that band**:

- campaign card record HG01 `0x99F8C8` / HG04 `0x99F950` (payload `0x99F960`): **tile 15**
  (`0x99FB40`), the tile of the plate's cell `(0,8)` — this record's second row runs
  right-to-left, tiles 15..8 = plate x0..56. 2 px, colours 10/11 → screen **(7,8)**, **(7,9)**;
- its sibling label record HG01 `0x99FB60` / HG04 `0x99FBE8` (12 blocks, no English word, so not
  in SPEC): **tile 12** — 3 px at tile-local `(0,4..6)`, colours 10/9/10, in the block starting
  `0x99FD80`, used by exactly one cell (plate `232,0`) → screen **(232,148)-(232,150)**.

A third candidate — one colour-2 px in a pad tile of the campaign record — renders **nowhere** on
the card screen (patching it changed 0 px), so it was left alone.

Pass 69's note "cell 0 rides the shared blank pad block" is half right: cell `(0,0)` does ride the
shared blank tile (tile 0, used by 45 cells), but both stray groups sit in tiles owned by a single
cell each — the JP word's own tails, not shared chrome.

## How it was found (the method matters)
A JP remnant is invisible to a JP↔EN ROM diff — the bytes are *unchanged*, so the stage never
touched them and no diff finds them. The two working probes:

1. **ROM side**: decode the record with `atlas_codec.dec` and look for tiles that are one colour
   except 1-4 isolated px of another. Palette index is *not* a discriminator here — colours
   9/10/11 are ordinary art colours in this atlas (the goban thumbnails in tiles 16-63 are full of
   them), so an "is it JP ink colour" filter lights up everywhere.
2. **Screen side**: blank a candidate tile on a scratch ROM (`work/gfx/p82/scratch.gba`, all other
   stages already applied by copying the current build), shot it (`tools/mgba_run.py … --frames
   3000 --route tools/routes/campaign_story.txt --shot 2920`), and diff the shot pixel-by-pixel
   against the build's shot. A candidate that is on screen changes exactly its own pixels: the
   campaign tile → 2 px, the sibling tile → 3 px, the third candidate → 0 px. That test decides,
   and it also proves no collateral change.

## Change
- `tools/gfx_hg04plate.py` SPEC `0x99F8C8`: the entry's optional 9th field now declares a wider
  BLANK box `(0,0,64,16)` — the word box stays `8,0-64,16` — so SPEC itself clears the tails at
  plate x0-7. `patches/gfx_mode_cards.tsv` regenerated from SPEC: one 960-byte run at `10090880`
  (`0x99F980`).
- The sibling record has no word, so its blanking stays a hand-written 64-byte row at `10091904`
  (`0x99FD80`), new = all pad colour `c`.
- The rebuild is **byte-identical** to the first hand-written version of the stage: build sha1
  `4a3ed845e0b5c268bb360c6aaf89c7d19ea5574b` (31 gfx stages).

## Proof
- Shot diff, f2920 of the new build vs the previous build: **exactly 5 px differ** —
  (7,8), (7,9), (232,148), (232,149), (232,150) — every one to the pad colour, nothing else on the
  screen moved, and the new shot is pixel-identical to the scratch ROM with both tiles blanked.
- `tools/qa_shots.py --update-baseline` over the full **26**-row tour (169 s): 25 rows
  byte-identical to the pinned baseline, exactly one row moved — `champion`
  (`tools/routes/champion.txt` f2200, the toured twin of this card screen)
  `2700 px x[2,182] y[3,156]` → `2705 px x[2,232] y[3,156]`: the 5 blanked px and the bbox
  reaching x232. Baseline re-pinned at 26 rows.
- `tools/smoke.py --smoke` ok; `tests/test_gfx_hg04plate.py` green (it **failed** while the
  campaign blanking was a hand-written row — see the gotcha).
- A new `campaign_card` battery row was drafted for this frame and then **dropped**: `champion` is
  the same screen, so the fix is already guarded by an existing row.

## Gotcha banked
- A hand-written row inside a SPEC-generated stage TSV trips `tests/test_gfx_hg04plate.py`: the
  shipped stage must equal what SPEC paints across the record's atlas window. Pad/tail blanking
  goes into SPEC's blank box (the 9th field), then the TSV is regenerated
  (`tools/gfx_hg04plate.py ROM --map 0x99F8C8 --tsv patches/gfx_mode_cards.tsv`).
- The HG04 u16 is blocks, not tiles: `blocks=8` = 512 B = 16 4bpp tiles. Index tiles as
  `payload + 32*t` and stay inside `atlas_window`, or you read the *next* record's atlas and
  think one record owns it (that is how "tile 33" and "128 tiles" got written down mid-pass).
- The tile order is not the map's raster order: this record's second row runs right-to-left
  (tiles 15..8 = plate x0..56). Decide a tile's screen position with the scratch-ROM shot diff,
  never by its payload index.
