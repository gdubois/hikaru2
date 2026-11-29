# Kana glyph geometry (game 2) - what `tools/kanahunt.py` feeds `tools/shared/tools/kana_ink.py`

Measured 2026-11-29 on `rom/Hikaru no Go 2 (Japan).gba` and the shipped
`build/Hikaru no Go 2 (English).gba`. Game 1's equivalent (`../hikaru/docs/re/freeplay-panel.md`:
one SJIS-indexed kana font at `0x6D000` feeding the panel plate pool) does **not** exist here:
game 2 has no per-glyph SJIS -> atlas-index table. Its kana/kanji are carried as *art records*,
drawn by the BG layer that owns them, and the only SJIS-ordered glyph grid in the cart is the
name-entry keyboard's own cell order. So the hunt template set is built from carriers, not from
one font.

## Carriers (HG04, `bpp=8`, payload = header + 16, 64 B/tile, `tools/hg04.py`)

| record | tiles | what it draws | state in the EN build |
|---|---|---|---|
| `0xEEEA54` | 160 | title attract card, JP rows (katakana + kanji words, ~12 px) | payload byte-identical to JP; drawn - stays JP (decisions.md 19) |
| `0x815DD0` | ~50 | kana grid / portrait rows of the name-entry blob | byte-identical; the kana panel is not drawn (decisions.md 13 + 23) |
| `0x817F60` | 244 | kana grid / portrait rows | byte-identical, not drawn |
| `0x81C130` | 218 | freeplay rules/support panel rows | byte-identical; the JP *banner words* of those screens live in the plate records below, which the build repaints |
| `0x81FC80` | 200 | name-entry keyboard art: `A-Z`/`0-9` panel **and** the kana/katakana grids | byte-identical; only the Latin panel is drawn (decisions.md 13/23) |

Byte-identity was checked per payload: `0x81C130` 0/13952, `0x81FC80` 0/12800, `0x817F60` 0/15616,
`0xEEEA54` 0/10240 differing bytes JP vs EN. The JP banner words the freeplay/rule/support screens
*do* get repainted for are separate one-word records owned by `tools/gfx_hg04plate.py`
(`0x866588` 対局モード, `0x825C04` 対局ルール設定, `0x826D4C` 対局サポート設定, `0x82596C` フリー対局,
`0x83CEE8`, `0x826468`, ... - that tool's `SPEC` is the list, pinned by `tests/test_gfx_hg04plate.py`).

## The one SJIS -> index mapping: the keyboard panel

Three u16 tables, 97 codes each, row-major over the panel's 15 x 7 cell grid:

- `0x6880B4` hiragana, `0x688178` katakana, `0x68823C` alphanumeric
- word order in ROM is byte-swapped SJIS (`82 40` reads as `0x4082` -> code `8240`)
- `0x8140` = empty cell, `0x0000` = end of table
- grid: origin `(8, 42)` px, pitch `16 x 14` px (measured off `work/qa/shots/name_entry_jp.png`,
  cell for cell, blanks included)

Template for cell `i` = the 8x8 window at
`((8 + 16*(i % 15)) & ~7, (42 + 14*(i // 15)) & ~7)` - snapped to the screen's 8 px tile grid,
which is why it is a *fragment* of a ~12 px glyph, not a whole glyph.

## Why `--classes 4` and what the hits mean

`kana_ink` matches a shape key (class-first-position canonicalisation), so it is palette-free but
geometry-fragments: an 8x8 window of one kana glyph also occurs in capsule chrome, goban grid
edges and Latin letter fragments. With `--classes 3` (the package default) the EN battery reports
738 hits, essentially all collisions. `--classes 4` (the driver's default) cuts to 594 over the
26 battery shots (601 including the five user state saves in `work/qa/ss0` + `build/`), and every
cluster was then read off the screenshots:

- `boot_en.png` 153 hits - real: the JP credit line (集英社 / テレビ東京 / 電通 / スタジオぴえろ ...),
  deliberate, decisions.md 19 (and 11).
- `name_entry_en.png`, `name_entry_female_en.png`, `confirm_dialog_en.png` (136/136/94 at classes 4,
  14/14/13 using only the 257 SJIS-labelled panel templates) - all collisions: the hit columns are
  the panel's circle-chain chrome at x=232 and the Latin/symbol pills, verified by crop
  (`work/gfx/p86/crops_NE_hits.png`).
- every other EN battery shot (<= 14 hits) - chrome/grid/button collisions, verified by crop
  (`work/gfx/p86/crops_other_hits.png`).

The `rom` half counts kana-shaped tiles in a *target* ROM (the JP cart and the shipped EN
build), then re-scans, record by record, the hg04 payloads the EN build repaints - the only
places a JP glyph bitmap can survive the patch. That repaint set is a measurement, not a guess;
`kanahunt.py`'s `EN_REPAINT` is its transcription and this re-measures it:

```
python3 - <<'PY'
import struct, subprocess, re
jp=open('rom/Hikaru no Go 2 (Japan).gba','rb').read(); en=open('build/Hikaru no Go 2 (English).gba','rb').read()
o=subprocess.run(['python3','-X','utf8','tools/hg04.py','rom/Hikaru no Go 2 (Japan).gba'],capture_output=True,text=True).stdout
for l in o.splitlines():
    m=re.match(r'(0x[0-9A-Fa-f]+)\s+blocks=\s*(\d+)\s+bpp=(\d+)',l)
    off,n,bpp=int(m[1],16),int(m[2]),int(m[3]); tb=32 if bpp==4 else 64
    if jp[off:off+16+tb*n]!=en[off:off+16+tb*n]: print(hex(off),n,bpp)
PY
```

22 records on the current build: the `bpp=4` ones are the `tools/gfx_hg04plate.py` plates, the
`bpp=8` ones are `0x813AF0`, `0xEC6FD0`, `0xEDE0E8`, `0xEE124C`. None of the five carriers above
is in the set - the EN build leaves their payloads byte-identical.

Shortcut: fragment matching cannot separate a Latin glyph from a kana glyph at 8x8. A pass that
needs that should template whole glyphs (16x16 windows) once the carrier's row pitch is decoded
(`kana_ink`'s own `shortcut:` note), or trust the carrier inventory above.
