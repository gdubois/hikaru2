## Pass 37 - the plate-repaint cluster deepens: one plate_core, three thin carrier adapters (2026-11-26)

### Scope

Refactor only - no new art, no CLI or table changes. The three live plate repainters
(`gfx_hg04plate`, `gfx_hg05plate`, `gfx_nameblob`) reimplemented the same painting
contract three times: blank-to-face fill, house-caps typesetting with three different
fit/advance rules (the duplication measured nine `typeset`-equivalents repo-wide, the
live ones being three), modal-ink selection, and the changed-bytes -> run-merged stage
TSV writer. All of that now lives in one deep core, `tools/plate_core.py`; the three
tools keep their CLIs, flags and word tables (`SPEC` / `TOGGLES` / `BANDS` / the
nameblob sweep map) exactly where they were and shrank to carrier adapters: parse args,
build the carrier, loop the table, call the core. The dead game-1 `gfx_*` tools and
`tools/shared` were not touched (ruled).

### Core

`plate_core.py`: `fit`/`grid`/`grid_fit` (the plate rule: `STYLES` order, scale 2 then
1, widest font first), `typeset_w` (the bar rule: first 1x font that fits),
`typeset_adv` + `centre` (the pass-31 pill advances, last-letter advance included),
`modal_ink` (hg05plate's semantics; `gfx_labelpaint`'s dead variant was NOT merged),
pre-write validation (`check_tables` - unknown word / word declared in two tables;
`check_slack` - a word box must sit on pixels the carrier map attributes to exactly one
cell) and output (`runs_from` merges a {offset: new byte} map into runs; `write_stage`
emits the gfxpatch grammar after the tool's own provenance header). The pass-33
shared-block rule is core `check_shared_blocks`: a block referenced by several map cells
must encode byte-identically from every one of them, enforced before any byte lands in
the ROM.

### What the extraction exposed

- **The plate "2x" style scales width only.** `typeset(word, 2, font)` widens every
  glyph cell and the advance but keeps the glyph's `len(font["A"])` rows, while `fits`
  gates on `7*2 = 14` px of height - the shipped banners really paint 7 rows of 2x-wide
  cells (pass 23 as shipped). Preserved verbatim in core, pinned in the test.
- **The hg04 block-budget check cannot run before pixel work.** Boxes legitimately ride
  shared trim/orb blocks whose final encodings agree (measured: a private-block-only
  rule would reject the pass-23 banners, the pass-33 strip tags and the pass-35 tab
  plate). The agreement check is core `check_shared_blocks`, run after the plate grid is
  composed but strictly before any ROM write - exactly where hg04plate already raised.
  Pre-paint validation that DID formalize: `check_tables` (hg04's `--map` / hg05's
  `--pair` must name a declared record, and one record cannot live in two tables) and
  `check_slack` (nameblob's sweep-map cell-ownership rule, previously inline).
- **The pills stage keeps its own row grammar**: one row per changed byte (the shipped
  `gfx_nameentry_pills.tsv` shape), while hg04/hg05 stages keep merged runs; both go
  through core `write_stage`, the grammar differs only in run merging.
- `hg05.typeset`'s docstring promised a 4-tuple with the font; it returned `(grid, w, h)`.
  Core keeps the 3-tuple.

### Byte-identity gate (the acceptance rule)

Every shipped gfx stage regenerates **cmp-identical** from the base ROM through the
command each tool documents (`--tsv` from `rom/Hikaru no Go 2 (Japan).gba`; the
collection-objs stage is the two-tool path: hg04plate `--map 0xEC6E20` + hg05plate
BANDS, rows in offset order). 13/13 byte-identical; the TSV copies pre-refactor are
kept in `work/ref1/`. Two stages had a **header drift**, fixed in the PATH not the
bytes: `gfx_matchbars.tsv` and `gfx_nameentry_gender.tsv` carried hand-written pass-15
/ pass-31 provenance comments the tool never emitted (the gender stage's comment even
claimed "cap item 0 untouched", which the shipped adv rule contradicts). They were
restaged with the tool-emitted headers; the data rows are byte-identical before and
after (the stage bytes the build applies did not move, `test_gfxpatch` / stage-shape /
stagescan stay green).

    gfx_matchbars           OK   gfx_title_banners      OK
    gfx_menu_bars           OK   gfx_options_banner     OK
    gfx_entry_bars          OK   gfx_rankrec_panel      OK
    gfx_mgmt_bars           OK   gfx_nameentry_pills    OK
    gfx_options_bars        OK   gfx_collection_banners OK
    gfx_survival_points     OK   gfx_collection_objs    OK (rows)
    gfx_nameentry_gender    OK (restaged header; rows byte-identical)

### Tests

New `tests/test_plate_core.py` (12 tests: membership raises, double declaration raises,
slack raises on unattributed box pixels, shared-block agreement/conflict, pill advance
centring incl. the pass-31 rule, font fallback orders, run-merge, stage grammar, and
the two adapters raising through the core). New `tests/test_gfx_nameblob.py` (4 tests:
the pills stage round-trips through the core to the shipped TSV rows byte-for-byte;
unknown stage paints nothing; a box whose sweep tile was deleted raises; a face index
the blob no longer shows raises). The two existing plate tool tests pass **unmodified**.
