## Pass 66 (2026-11-28): the collection tab labels ship - three katakana sprites paint outlined Latin

### Scope
The screen-bounded 4bpp adjudication (`work/hgscan2/adjudication.tsv`, pass-63 tooling) left five
`jp-text-unstaged` rows, all on the `collection` route at f3450. Two of the five - the pill carriers
`0xEE37C4`/`0xEE519C` - hold no lettering at all (caps/borders/bands only; renders
`work/gfx/tabs/jp/`), so the actual words are three standalone outlined katakana sprites riding on
top of the pills: `0xEE572C`+HG05 `0xEE5754` コレクション, `0xEE59FC`/`0xEE5A1C` エチケット,
`0xEE5C3C`/`0xEE5C5C` トレード.

### Change
- `tools/gfx_hg05plate.py`: three `BANDS` entries - `0xEE572C "Collection"`, `0xEE59FC
  "Etiquette"`, `0xEE5C3C "Trade"`. Item order measured from live OAM at f3450
  (`work/gfx/tabs/order.py` over `tools/probes/collection/f003450_oam.bin`): `0xEE572C` streams
  its 16x16 piece LAST (x84/x116/x148). Ink declared not modal (body 0, fill 11 mid-blue core,
  edge 4 dark-navy outline) - the modal pick would invert the JP look.
- `patches/gfx_collection_tabs.tsv`: 3 runs / 1536 B over the whole payloads (no JP glyph pixel
  survives); after `gfx_rules_values.tsv` in `build.py GFX_STAGES`.
- Copy: COLLECTION 59px / ETIQUETTE 53px / TRADE 29px in 80/64/48 canvases, widest house caps
  (GLYPHS 1x) - same style as the sibling Latin tab art (`0xECC408` family). No fitting-ladder
  downgrade needed.
- `tests/test_gfx_collection_tabs.py` (round-trip, canvas/fit per pair, kanji-free ink - JP AA
  shades 12/9/6 gone - pill payloads byte-identical, write-range non-overlap); `docs/text-index.tsv`
  row g20; `docs/text-index.md` regenerated.

### Coordinator verification
Build sha1 `3dfbca6c…` (24 gfx stages); `check.py` 306 passed / 12 skipped; `smoke.py` ok; battery
**22/22 rows match** (the tabs ride at f3450, off the tour's `collection` f5700 sample - baseline
unchanged by construction). Built-ROM shot `work/gfx/tabs/built_f3450.png`: COLLECTION /
ETIQUETTE / TRADE outlined, kanji-free. Scratch proof `work/gfx/tabs/after_tabs_f3450.png` vs
`before_jp_f3450.png`; `gfx_stagescan` overlap rule: 596 rows, 0 collisions.

### Also landed here
The pass-63/65 adjudication probes were committed as `fbf4104`
(`tools/hg4bpp_*.py`, `tools/screen_*.py`); their evidence dir `tools/probes/` is gitignored (it
holds the OAM/VRAM dumps and crops, like `work/hgscan`).
