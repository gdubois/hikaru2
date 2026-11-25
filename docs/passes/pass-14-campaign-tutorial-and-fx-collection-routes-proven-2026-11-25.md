## Pass 14 - campaign / tutorial and FX-collection routes proven (2026-11-25)

### Scope

**Two new cold routes, both shot-proven on an EN scratch build** (`work/tut/scratch.gba`,
`tools/textins.py` over the whole 1427-line overlay; no build.py, no qa_shots.py):

- `tools/routes/collection.txt` - main menu -> マネージメントモード -> **碁石コレクション**
  submenu -> the **EFFECT EDITOR**. Frame map in the route header: f2400 the Management
  submenu, f3450/f3600 the collection submenu (コレクション / エラitt / トレード, engine
  line 碁石ブラウザへ / エフェクトエディタへ), f5700 the effect editor with its
  対局用 / 勝負手 slot panels, 装備中, the 玄武の碁石 stone row and the **empty blue FX list
  box (~66 px = 8 cells)** - the field that draws the `6F7320` asset names.
- `tools/routes/campaign_tutorial.txt` - main menu -> キャンペーンモード -> ニューゲーム ->
  the campaign story (葉瀬中 理科室, ヒカルの部屋, the blue speech bubble) -> the
  **tutorial goban** with the lesson label box 「1-1 / 関わりどまる」, the purple
  commentary bubble, and lesson 1-2 「囲われ取る」 (f4720-f22320).
- `tools/qa_tour.py`: two new rows (`collection`, `campaign_tutorial`) on those routes;
  the tour runs green over all of them (shots in `work/qa/tour_en`, sheets read).
- `tools/scenewalk.py` (new, committed): runs a long route and keeps one shot per distinct
  screen, comparing a banner band and naming the live text pointers back to their slots
  through the `textins.py` log. This is what cut the 25 574-frame campaign walk to 62
  reviewable shots.

**`6F7320` is now fully translated: 105 FX asset-name rows added** (the last 105 rows of
that stream; pass 13 had left only the control-hint row `0x6F761C`). Scheme inside each
JP line's own column budget (2-10 cols, verified by `enwidth.py 6F7320-6F74C0` =
0 over-budget):

- action words ツギ/最良/石取/任意 = `Lnk / Best / Take / Any`, series
  炎 Fire · 水系 Wtr · 雷系 Bolt · 花系 Flwr · 聖獣系 Beast · 花札系 Cards · 可愛い Cute ·
  擬音系 Sfx · 武器系 Arms · 平安系 Heian · 宝石系 Gems · 松竹梅 Pine · 宇宙系 Space, so the
  8-cell rows read `FireLink`-style compounds at 7-8 cells (`FireLnk FireBest FireTake
  FireAny WtrLnk BoltTake SpaceBest`...);
- character FX use the glossary names inside the 4-6 cell budgets: `Hikaru Sai Waya Sumi
  Fuku Ochi Nase Akira` (伊角 -> **Sumi**, game-1's Sumikoro; フク -> **Fuku**, pass-10's
  ruling); 雷神/風神 = Raijin/Fuujin and 秀策 = Jaku kept as Japanese (the glossary already
  keeps nakade/sabaki/aji); `NormLnk NormBest NormTake NormAny RivlBest Combo`;
- 合成 = `Mix`; the guardian/BG rows reuse batch-2b's romanisation (`Seiryu FX`, 9 <= 10),
  `BGなし` -> `No BG`;
- **the one-kanji mix names (雨 炎 光 像 裂 円) carry a 2-column budget**, so they are
  two-letter codes (`Rn Fr Lt Im Tr Cr`). Their field on screen is wider (~8 cells), so a
  later layout pass can restore the words; the gate forbids it today.
- gate: `6F7320` added to `TUTORIAL_TABLES` in `tests/test_enwidth.py`, so shape and
  budget of all 105 rows are pytest-gated.

### Field widths measured

The `6F7320` name field is the effect editor's blue list box: **~66 px = 8 cells**
(work/tut/w4, w5 f5700 - zoomed tile grid), matching pass 13's "2-8 column fields" guess.
The JP line budgets (2-10 cols) are stricter and are what the rows were fitted to.

### Not on screen, and why

The effect editor opens cold, but **its name list is empty and stays empty**: a fresh
SRAM (what every cold route gets) has collected no FX. Probed on the editor and the
トレード grid: L, R, B+L, B+R, A+L, A+R, START, the whole D-pad and A (work/tut/p17-p20,
w4, w5, w6) - no name ever draws, the trade grid shows 93 empty slots and answers no key,
and A on コレクション (the stone browser) does nothing (w6 stops dead at f3450). The
collection only fills by winning campaign / problem-course content, which no cold route
reaches yet. So the 105 rows are **translated to measured widths and gated, but not yet
shot-rendered**; the shot proof waits on a save with collected FX.

The same holds for the campaign parlour: `work/tut/walklong.txt` A-mashes every 148 frames
and `scenewalk.py` ran it to **f138 074** - the scene list stops changing at **f25 140**,
where the game waits on the tutorial board (lesson 1-2 「囲われ取る」, the marked points
want D-pad + A, not A). So the `75C600`/`75C618`/`75C640` parlour choice lists
(`Yes / Go to lobby / Go to parlor / Go to karaoke ...`) and the `75D120`+ analysis rows
are **not reachable by button-mashing cold**: the stretch needs real tutorial play, which
is the next route to build. `--only "Go to |ANALYSIS|parlor|..."` matched no live pointer
in 138 074 frames, corroborating that those streams never went active.

### Extraction gap (new Phase-4 remainder)

Nothing on the collection or campaign-tutorial screens comes from the extracted corpus:

- the stone-collection / effect-editor / trade labels (対局用, 装備中, 玄武の碁石, 石取り,
  交換数, エリート, セーブ / ロード / ファイル名変更, コレクション / エラitt / トレード ...)
  are **baked tile art** - no SJIS string in the ROM;
- the submenu's engine line (`碁石ブラウザへ` 0x6F1604, `エフェクトエディタへ` 0x6F1613,
  `トレード` 0x6F1628) and the editor's 石取り/交換数 labels (0x081644/0x081684) **are**
  engine strings but sit in unextracted pools `0x6F1600-0x6F1640` and `0x0816xx` - the
  tables jump from `6F01F0` straight to `6F74C4`;
- the whole campaign story + tutorial commentary (blue bubble, purple bubble, lesson label
  box: 「筒井さん！」, 「まずは」, 「囲」, 「これがスミ。」, 「1-1 関わりどまる」) has **no slot
  string anywhere in the ROM corpus**. These screens stay Japanese until that block is
  extracted - the pass-9 record pass did not cover them, and the 75D120-77FDE0 analysis
  rows / 7BECC4 commentary stream do not render on this stretch of the campaign.

### Bubble / box audit

Read every rendered sheet of the new screens (w1, w4, w5, w6, p14b-p20) plus the
in-match SELECT-menu descriptions:

- **no EN overlay string renders on the new collection or tutorial screens** (baked art /
  unextracted), so no mid-word wrap or clipping can appear there;
- the SELECT-menu description rows (pass 10's `6CF840`-`6CF868`) were refitted at word
  boundaries: `Ask the rival to↓agree to END GAME.`, `Take back a move↓and play it again.`,
  `Resigns the game.`, `Runs the territory↓ANALYSIS.`, `Shows the best↓move.`,
  `Changes the match↓OPTIONS.`, `Changes the match↓SUPPORT.`, `This menu is not↓available now.` -
  every line <= 18 cells, the box measured 18 x 2 in pass 12. `enwidth.py` still flags
  these rows (the JP originals are one 44-cell line that the engine hard-wraps, so the
  JP-line proxy is wrong for this box); the measured box is the binding budget, the same
  ruling pass 13 logged for the 75C600 problem-course choices.

### Gotchas

- `tools/mgba_run.py` writes shots with **`--shot-out`**, not `--out`; the skill's
  `sheet.py` takes `--out` (and `--from`/`--to` are plain ints, not `fNNNN`).
- `scenewalk.py`'s live-pointer probe only ever names the stale name-table slot
  (`0x6873F0`) on these screens - the story/tutoral streams are not pointer-referenced
  in the `0x08FB0000+` tail, which is itself evidence they are not overlay slots.
- A second A press inside the collection submenu (on コレクション) is inert with an empty
  collection: the run keeps walking but nothing changes, which reads like a stale route if
  you only watch the last shot.
