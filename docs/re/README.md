# Reverse-engineering notes (game 2)

Everything here describes **this** dump: `rom/Hikaru no Go 2 (Japan).gba`, SHA-1
`c2ba3a59aaa0a6f607d570500f4d085222869908`, header `HIKARUNOGO2` / game code `AKEJ` / maker `A4`
(Konami), 16 MB, released in Japan 2002-07-18.

- `method.md` - how to probe this ROM, and the Phase-1 questions still open.
- `upstream.md` - what already exists out there, and what it is worth.
- `kinship-with-game1.md` - measured comparison with `../hikaru` (game 1): what the two dumps share, what
  they do not, and which tool scripts can be reused as-is.
- `text.md` - text architecture: SJIS, NUL-separated pools, the `0x81AB` line break, where the banks live, what the pointers look like, free space.
- `text-tables.tsv` - the 101 pointer tables of >= 4 slots (from `tools/txtmap.py`), one row each: table range, slot count, target span, first string.
- `graphics.md` - container families (HG03/HG04 parse unchanged here, HG02/HG05/HG06 do not), LZ77 facts, and the first DMA-to-VRAM proof (name-entry atlas at `0xF447D0`).
- `kana-atlas.md` - where this cart's kana/kanji *bitmaps* live (HG04 carriers, no SJIS-indexed
  font), the keyboard panel's SJIS -> cell tables, and what `tools/kanahunt.py` feeds the shared
  `kana_ink.py` shape hunt.
- `kana-hunt.md` - the exhaustive JP hunt report: shot/ROM/text totals, what was deliberate, what
  is a fragment collision, and the 21 leftover text rows it found.
- `name-entry.md` - the name-entry screen's engine map (scene state block, walk/zone/handlers,
  char tables, art objects) and the pass-100 two-layer kana lock (`patches/code_kanaoff.tsv`).
- `seam.tsv` + `tool-seam.md` - this repo's tool layer measured against the shared package: the
  `coupling.py --tsv` inventory rows and the per-tool stay verdicts (`generic` is a filter, not a
  verdict; pass 46 moved both out of the package README).

Game 1's own RE notes live in `../hikaru/docs/re/` - `graphics.md` there is the method we follow (atlas
records, DMA-to-VRAM proof, sweep cost), but **every address in it is game 1's**. Read it for technique, not
numbers.
