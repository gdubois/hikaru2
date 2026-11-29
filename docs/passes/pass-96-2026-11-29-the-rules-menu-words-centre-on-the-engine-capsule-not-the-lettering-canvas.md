## Pass 96 (2026-11-29): the rules-menu words centre on the engine capsule, not the lettering canvas

### Scope
Next 5 - the rule-16 pill/menu audit (status of pass 95: the checker `tools/shared/tools/pillalign.py`
(gitlink `bc90bc3`) existed, no box table, nothing measured in game 2). Non-goals: pill/menu **art**
(untouched JP everywhere - only HG02 tile-attr x bytes move), the battery/smoke/BPS, anything in
`tools/shared`, and the VS-counter labels (Next 1, engine slice).

### The boxes, not the eyeballs
`tools/pillboxes.py` emits the box table from the plate stages: HG02 record -> the item runs the stage
paints -> the label's tile-attr names the **VRAM slot** the pair streams into -> the frame's OAM says
which OBJ paints that slot -> union of their screen rects. Ink colour = the pair's modal ink index
through the frame palette, cross-checked against both shots' histograms. 31 rows, `docs/qa/pillboxes.tsv`,
each row pinned to a route/frame in the table's header comment.

The ten pause/rules pills are the exception, and the reason this pass exists: the capsule the engine
paints behind each label is chrome, not plate art, and the lettering **canvas** the composer centres on
is neither the capsule nor concentric with it. `tools/pillcapsules.py` reads the capsule faces off the
shot (the modal face colour run around the canvas - JP and EN agree, the art is byte-identical):
interiors **x6..74** and **x82..150**, centres **40** and **116**. Pass 74's centres (40/116) were
right; its interiors (x10..70 / x84..148) were 4 px narrow at each end, and the canvases centre on
43.5 / 119.5. So the ten `pm_` rows are capsule rects, and rule 16 is measured against those.

### The pause panel: every word hugged right by 3 px
`pillalign.py` over the capsule rows, EN `survival_game` f8000: all ten ink bands sat **3 px right** of
their capsule centre (deltas 6-8 px, worst HINT / UNDO / PASS / SCORE / REVIEW / RESIGN / PAUSE at 6-7),
while the untouched JP art measures 0-3 px. Pass 74's `ATTR_DX` (+1..+4) had centred the *canvas*, which
is 3 px right of the capsule. Fix = the same mechanism (x_attr bits 0..8 of the word's items, tile bytes
never move), 3 px back:

| word (JP) | dx before | dx after | JP margins L/R | EN before | EN after |
| --- | --- | --- | --- | --- | --- |
| End game (終局確認) | +1 | -2 | 10/11 | 14/8 | 11/11 |
| Resign (投了) | +2 | -1 | 21/23 | 23/17 | 20/20 |
| Pass (パス) | +2 | -1 | 22/23 | 26/20 | 23/23 |
| Pause (中断) | +2 | -1 | 22/25 | 23/17 | 20/20 |
| Options (オプション) | +1 | -2 | 5/6 | 17/11 | 14/14 |
| Undo (待った) | +4 | +1 | 15/16 | 26/20 | 23/23 |
| Review (検討) | +1 | -2 | 22/21 | 23/17 | 20/20 |
| Hint (ヒント) | +4 | +1 | 17/18 | 25/21 | 22/24 |
| Score (地合分析) | +1 | -2 | 10/11 | 23/17 | 20/20 |
| Support (サポート) | +3 | 0 | 11/12 | 17/11 | 14/14 |

Regenerated `patches/gfx_matchbars.tsv` - the shipped stage carries the attr bytes, so a composer edit
alone ships nothing.

**Pass 74's gate was measuring the wrong extent.** Its `test_select_menu_words_centred_on_their_pills`
decoded runs and counted a tile row that holds any ink, which also counts the canvas's **zero-padded
columns**: `End game` read as spanning 13-68 where the screen shows 20-66. The ink centre it asserted
was the canvas centre, so pass 74's "centred within 2 px" claim and its 0.5-4.5 px pre-shift offsets
were artifacts of that over-count, not a regression this pass introduced - the shift it shipped had
already moved the visible words 3 px right of the art. The test now walks the atlas **pixels**
(visible ink only) and asserts against the capsule centres 40/116, with the panel's 3 px
OBJ-group bias (`BIAS`, record x13 vs shot canvas x16) spelled out. Without that correction the -3 fix
trips its own gate (|37.5-40| = 2.5).

### Management submenu: the shared edge is the right one
`mgmt` f2000 - a plain vertical menu over a flat chrome panel, no pill art, so rule 16's menu clause
rules ("give every row the same alignment and indent"). JP's own column edge is the **right** edge:
ink right edges Collection **213** / Records **210** / Games **211** / Options **212**; EN arrived ragged
at 204 / 211 / 205 / 211 because the composer centred each word in its own canvas. `ATTR_DX`
`0xF72300 {"Collection": +9}`, `0xF720C0 {"Games": +6}` -> EN right edges 213 / 211 / 211 / 211: one
edge down the column, on JP's side, no word clipped, no pixel of the panel touched
(regenerated `patches/gfx_mgmt_bars.tsv`). **Deviation recorded:** rule 16's "one edge" is read as
*JP's* edge, which for this menu is the right edge, not a left edge.

### The table's exceptions (commented rows, with the numbers)
- `gt_Collection` / `gt_Records` / `gt_Games` / `gt_Options`: see above. Kept as comments - `pill` would
  report OFF-CENTER on the untouched JP art too (the words are flush-right by design) and `menu`
  compares left edges, which differ because the words differ in length.
- `rr_labels` (rankrec f2450, map `EDDF98`): the three label cells do share one indent - EN ink
  `FFFFFF` left edges 13/13/13 (TOTAL x13-46, CAMPAIGN x13-66, PROBLEM x13-56), JP's 23/23/23
  (x23-45, x23-66, x23-56) - but no single box holds only the labels: the value text (same white) sits
  in the gaps between label rows, so the checker counts 5 bands and reports UNEVEN-INDENT on the
  untouched JP shot as well; three per-cell boxes would each hold one band and check nothing. The old
  row's `ink 000000` was the label cell's **background**, which fills every column - the 0/0/0 indents
  it printed were chrome.
- `mm_Management` / `gt_Management` are the letter-row band (9 px) of their 16-px canvases: the bar's
  own highlight carries the letters' colour on the canvas's other rows and the mask cannot tell them
  apart. Boxes checked against the JP shot, whose labels sit on the same rows.

### Verification
`pillalign.py` on every route's shot against the one table (JP shots as the guard):

| shot | rows | EN |
| --- | --- | --- |
| `menu` f2000 | mm_Campaign / Freegame / Survival / Management | deltas 1/1/1/1 |
| `mgmt` f2000 | gt_Management | delta 0 |
| `options` f2000 | op_Rename / Erasedata / Keysetup | deltas 1/1/1 |
| `collection` f3000 | cb_Collection / Etiquette / Trade | deltas 2/0/1 |
| `freeplay` f13400 | fs_Newgame / Load / Linkgame | deltas 1/1/1 |
| `champion` f1900 | ch_Newgame / Load | deltas 1/1 |
| `survival_game` f8000 | the ten pm_ rows | deltas 0,0,0,0,0,0,2,0,0,0 |

All 24 live rows within `tol = 2` on the shipped English shot, each screen's fixed shot under
`work/gfx/p96/<route>/en/f######.png` (pre-fix pair kept in `<route>/en_pre`, `jp_pre`). JP guard:
the ten capsule rows read 1-2 px for nine of ten (`pm_Pause` 3 px - JP's own `中断` ink, art untouched),
which is what validates the rectangles; the bar rows (mm_/cb_/fs_/op_) are NOT JP-centred because the
JP katakana fills its canvas and JP's own layout is flush/ragged there (pass 19 / pass 60 notes), so
those rows are an English gate by design.

Built by the coordinator from this worktree: `build/Hikaru no Go 2 (English).gba` sha1
`e68118a5da9b0fbc1d3efc0c74c10ba9f44f3125`, 31 gfx stages, build.py's drift + write-range asserts
clean - identical to the scratch ROM (`work/gfx/p96/scratch.gba`) the shots above came from.

### Open bug found, not fixed (out of rule-16 scope)
The MANAGEMENT title bar (pair `0xF71140`, drawn at the main menu too) letters **white** `FFFFFF`
against that bar's near-white face at the main menu, where JP's katakana there reads dark `292929`
(the same pair on the Management submenu is white on JP as well, so the ink index resolves per screen
palette). The lettering is legible-but-flat on light chrome; fixing it means letting one stage letter
with a screen-specific palette - colour plumbing, not centring. Filed under Open bugs.

### Commands
    python3 -X utf8 tools/pillboxes.py work/gfx/p96/scratch.gba --route R --frames F [--only pair,..]
    python3 -X utf8 tools/pillcapsules.py work/gfx/p96/survival_game/en/f008000.png
    python3 -X utf8 tools/shared/tools/pillalign.py work/gfx/p96/<route>/en/f######.png \
        docs/qa/pillboxes.tsv --only <rows on that screen>
