## Pass 33 - collection screen and the survival leftovers: the strip tags are block-budgeted (2026-11-26)

### Scope

Attribute the collection/battery screen (`collection` f5700, art untouched until now) and the
pass-30 leftover words (平均ポイント / コースセレクト / サバイバル), then repaint what is a
verbatim ROM carrier. Two new stages, two new tool paths, no text work. Proof ran on a scratch
ROM (`work/gfx/g33/scratch.gba` = base ROM + the two stages); the battery, build and BPS stay
with the coordinator.

### Attribution

Collection battery frame (f5700 = the stone browser; the battery row is one frame):

| element | carrier | class | action |
|---|---|---|---|
| 碁石コレクション corner tag (top strip, x0-80) | HG01+HG04 BG plate `0xEAE528` (map 30x2, atlas 11 blocks) | verbatim BG art | painted COLLECTION |
| 対局用 (right panel title) | HG02+HG05 pair `0xECAEE8` (4 items: 16x8, 32x8, 16x16, 32x16) | verbatim OBJ art | **not painted** - see Blockers |
| 装備中 (under it) | not in `0xECAEE8`; sentinel credits the 0xECD640-0xECD9E0 windows, no single pair owns it | mixed | **unattributed** |
| 玄武の碁石 (stone-row title) | HG02+HG05 pair `0xECC3E8` (2 x 32x16 = 64 px) | verbatim OBJ art | **not painted** (64 px cannot hold GENBU SET + the set-name rows are engine text, table 6F74C4) |
| the goban, the dot row, the panel chrome | BG/OBJ chrome (`0xECC...`, `0xECED00` group) | decorative | keep |

Survival course select (f4600, route `survival_course.txt`):

| element | carrier | class | action |
|---|---|---|---|
| サバイバル corner tag (top-left, x8-63) | HG01+HG04 plate `0xE8CDF0` | verbatim BG art | painted SURVIVAL |
| コースセレクト banner (x32-207, y8-41) | HG01+HG04 plate `0xE8D088` | verbatim BG art | painted COURSES |
| EASY / NORMAL / HARD course pills | HG05 pool labels (pass 21) | engine text | already EN |
| 平均ポイント | HG02+HG05 pair `0xE90300` item 0 - one 64x32 OBJ holding the panel bar, its grey strip and the katakana | verbatim OBJ art baked in chrome | painted AVG POINTS (new BANDS path) |
| STAGE 01, VS, REMATCH on the same pair's other items | `0xE90300` items 1-3 | already Latin in the shipped art | nothing |
| EASYコース / NORMALコース / HARDコース / EXTRAコース | HG01+HG04 plates `0xE8D82C` / `0xE8E010` / `0xE8E8F4` / `0xE8F098` | verbatim BG art, attributed but **no reachable frame draws them** (a lost stage ends the ladder, so STAGE 02+ and its banners never render) | painted EASY / NORMAL / HARD / EXTRA, proof-by-plate only |
| 初級者向けコース, names, rank rows, 九路盤/黒番/逆2目 | engine lines / pool names | engine text | shipped in other passes |

### What the strip tags cost (the house rule this pass adds)

An HG01 plate can only hold a new word inside the run of map cells whose atlas blocks are not
shared with a cell outside the word - the strip tags have 11 / 8 atlas blocks, so 碁石コレクション
owns cells 0-9 (80 px) and サバイバル cells 1-7 (56 px; cell 0 rides the strip's shared body
block). STONE COLLECTION needs 95 px at 1x, so the tag takes pass 19's ruling for the same
phrase and reads COLLECTION; SURVIVAL lands on 1x house caps. The four 176x24 course banners
have 72-96 px of unshared plate, so HARDコース / EXTRAコース lose their noun and the select
banner reads COURSES. `gfx_hg04plate` now refuses (loudly) a box that crosses shared art, and
records may carry a wider *blank* box so the JP ink can be erased from cells the English word
is not allowed to paint (blanking every cell of a shared block identically keeps the atlas
consistent).

### Tools

- `tools/hg05.py`: `SIZES` + `item_dims(label, tiles)` - the OAM shape/size of a pair item.
  This was guessed from the tile count before, which was only ever right for the height-16 bar
  families; `gfx_pairview` had the table with the shape/size key swapped, so mixed-height pairs
  (the collection labels, the survival panel bars) rendered as nonsense. Both tools now read
  one definition, and `gfx_hg05plate` sizes its canvas from the attrs (single-tile 8x8 tails
  are still blanked, not counted).
- `tools/gfx_hg05plate.py`: `BANDS` spec + `repaint_band()` - box-limited rewrite of a label
  baked inside a chrome sprite (the 平均ポイント bar). `bar_words()` folds SPEC / TOGGLES /
  BANDS together for the TSV header and preview.
- `tools/gfx_hg04plate.py`: optional 9th record field = the wider blank box (above).

### Stages

- `patches/gfx_collection_banners.tsv` - 7 HG01+HG04 plates, 26 runs / 7,520 B.
- `patches/gfx_survival_points.tsv` - pair `0xE90300` item 0, 1 run / 1,024 B.
Both wired into `build.py GFX_STAGES`; text index rows g12 / g13. `tools/check.py` green
(110 passed, 12 skipped); the four shipped HG05 bar stages and the BOY/GIRL stage regenerate
byte-identically after the dims change.

### Proof

`work/gfx/g33/proof.png` (base ROM + both stages, no text overlay): survival course-select
f4600 reads SURVIVAL / COURSES / AVG POINTS with the panel chrome and orbs intact; the stone
browser f5600 reads COLLECTION in the top strip (the three OBJ words there are still JP).
Plate previews: `work/gfx/g33/g33_hg04prev.png`, `work/gfx/g33/avgpts_en.png`.

### Battery expectation

`collection` flips SAME -> DIFF, diff bbox x[0,80] y[0,16] (the corner tag). The survival rows
(`survival_course` / `survival_game` / `survival_normal`) gain diffs at x[8,64] y[2,16] (tag),
x[32,152] y[8,41] (COURSES banner) and x[3,67] y[107,139] (AVG POINTS bar). No other row moves:
the four course-banner plates are not drawn on any recorded frame.

### Blockers / next

対局用 and 玄武の碁石 are attributed (`0xECAEE8`, `0xECC3E8`) but not painted: the label sprites
of these pairs are mixed-height (16x16 next to 32x8) and HG02's x/y are group-relative, so the
canvas-centred `repaint()` would chop the word - they need per-item vertical placement (the
BANDS box, per item) plus objmap boxes at f5600 to pin each sprite's screen row. 装備中 has no
carrier yet: sentinel at f5600 credits `0xECD640`-`0xECD9E0` windows in the panel region but no
single pair header owns the glyphs.
