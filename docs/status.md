# Status

## Resume here (2026-11-27, after pass 62)
- **Ruling 19 closed the last graphics targets (pass 62)**: user shown the pre-title splash
  (g03) and the title card (g02) ruled the legal/copyright blocks **stay Japanese** - supersedes
  ruling 17; both index rows `open -> nothing`, and no `open` gfx row is left in the index.
  Pins: hgscan montage `--pal` RGB/L pin in the package; byte-exact `--save-state`/`--state`
  WRAM round-trip tests in both repos. The standing plan for what remains is pass 62's
  "What is left" list (in-match panel family -> campaign pools `0x99C2E0`/`0x98DE78`/`0x993A78`
  -> 4bpp re-render adjudication -> the text translation queue). Gates: 211/12 here, 166/6 game 1.
- **Shared tool layer expanded (pass 61)**: `screenprobe.py` one-call screen attribution replaces
  the vramfind+lzmatch+vramsum+blobs chain (f2920 dump: 1,758 blocks, 239 runtime-only, 0 LZ - the
  documented picture, in ~4 s); `tileocr.py` OCRs screens against a font atlas; `atlas_clone.py`
  plans a record clone (name-entry atlas `0xF447D0`: 0xB910 bytes, no absolute pointer refs, cave
  `0xFB4488`); `hgscan --pal` recolours 4bpp renders and montages carry burned record offsets.
  `mgba_run.py --state/--save-state` (both repos) warps raw mGBA states - proven at name-entry
  f900 and title f4200. Pass 60's hgscan prerequisite is fixed in the package (`a4ff287`): the
  whole-dump re-render of `work/hgscan` is still owed, with labels now readable off the sheets.
  Gates green on both repos (210/12 here, 165/6 in game 1); shared at `9cb96ad`.

- **Whole-dump vision audit of `work/hgscan` (pass 60)**: all 1,615 PNG-bearing records read (8
  montage sheets + a pixel-dedup pass down to 434 distinct contents, `work/hgscan/crops/`). Two
  results. (a) **The shipped title card is Japanese and no stage touches it**: `title_en.png`
  shows 「ヒカルの碁 2」 + the 「GO!」 burst and the credit block 「© ほったゆめ・HMC・小畑健／エル」
  「／集英社・テレビ東京・電通・スタジオぴえろ」 above the Latin (c) line; g02 is still `open` and
  its nine HG04 records (`0xEE8AD8` `0xEE96E4` `0xEEB0F4` `0xEECF04` `0xEEEA54` `0xEF17C4`
  `0xEF4D20` `0xEF8280` `0xEFEAC8`) are all unpainted, the text rows living in `0xEEB0F4` /
  `0xEECF04` / `0xEEEA54`. (b) **The dump cannot show 4bpp art**: hgscan resolves an HG05 run at
  `HG05 header + run_off` where `hg05.py`/`gfx_hg05plate` use `(header + 16 + 8*count) + run_off`,
  and its 4bpp plane order renders the shipped FREE GAME tag (`0x8259F4`, payload `0x825A04`) as
  vertical stripes under all three candidate layouts (`work/hgscan/crops/_strip_all.png`) - so
  1,455 of the 1,615 records (all 4bpp: 1,333 hg05 + 120 hg04-b4 + 2 raw windows) cannot be
  adjudicated by eye, while the 157 8bpp reads are legible (`OPTIONS` at `0xEE124C`, `EQUIP` at
  `0xEC6FD0` show up verbatim). Coverage by arithmetic: **72 records sit inside a shipped
  `patches/gfx_*.tsv` stage**; 24 more carry JP with no stage - g02's five text/logo records, the
  pass-59 tab words `0x829510`/`0x829690`/`0x8299D8`, tab strips `0x829D50`/`0x82ABB0`, panel rows
  `0x834B28`/`0x834CA8`/`0x834DA8`/`0x834EA8`/`0x835068`/`0x8374C8`/`0x837680`/`0x8377B8`/
  `0x83C908`/`0x83CA88`, file-select `0xEDB000`, and the campaign pools `0x99C2E0`/`0x98DE78`/
  `0x993A78`. Prerequisite before any per-pool JP verdict is trusted: fix hgscan's HG05 base and
  4bpp plane order and re-dump (not attempted - read-only pass).

- **Free-play setup chain: bars + corner tag ship as HG01+HG04 plate paint (pass 59)**: pass-54's
  "family A = hg05 label pair" was wrong for every bar - sentinel-ROM probes at the anchors put
  キャラクター選択 `0x83CEE8`, 対局モード `0x866588`, 対局ルール設定 `0x825C04`, 対局サポート設定
  `0x826D4C`, the 成績管理 band `0xEDC908` and the フリー対局 tag `0x82596C` on BG plates
  (`gfx_hg04plate` SPEC, body 15 = bar yellow / ink 3 = black), and only the マニュアル /
  オートハンデ / チャレンジ buttons are HG05 pairs (`gfx_hg05plate` SPEC). **Shipped**:
  `patches/gfx_freeplay_bars.tsv` (22 runs) + `patches/gfx_freeplay_words.tsv` (3 runs) wired into
  `GFX_STAGES`, text rows g16/g17, pins `tests/test_gfx_freeplay.py`; built image sha1
  `7d2545f18a05707ba04f4e1669665748d4d6d3d8` (was 513173be). Regression 0 px at
  title/menu/name_entry/freeplay_resign - and that last one says the resign panel's フリー対局 tag
  is a different carrier, still open. Still stopped in the family: the rules/support tab words (the
  tab strip pair `0x829D20`/`0x82AB80` bakes the same katakana and shows through the transparent
  word art - fix shape: strip + words in ONE stage) and FILE SELECT (`0xEDAFC8` items 4/3/2, ink
  runs past the right orb). Panel rows (九路盤 … 最良) are ROM-unique HG05 runs at
  `0x834B48+`/`0x8374xx`/`0x83C9xx` - same tool, not the shared pool, some words twice
  (`0x834EC8` + `0x835088`). New route `tools/routes/freeplay_support.txt`; battery rows that move:
   freeplay_game family frames, rankrec f2450, the f7500 tag, freeplay_support (new row);
   freeplay_resign / title / menu / name_entry unchanged. Shots `work/gfx/p59/ab/new/` (built
   image) vs `.../ab/prev/`, probes `work/gfx/p59/probe*.py`. VS-board counter labels (`0 勝` /
   `0 分` = wins/draws, rankrec rows are `0勝/0敗/0分`) are raw tile art in the `0x800000` block -
   two 12x12 glyphs pinned at `0x802000-0x802200` (screen 164,50) and `0x805400-0x805600`
   (176,50), no HG record header, block-local (not the shared pool): a `gfx_nameblob`/`plate_core`
   blob-map job, the rest of the counters need the same 1 KB sweep at their own x.
  Fix after playtest: built f2350 read GAME MOD - `0x866588`'s cells stop owning atlas blocks at
  x127 and `plate_core.check_shared_blocks` skips (not raises) a block whose first-seen cell is
  unchanged, so 2x FONT4 lost its final E; GAME MODE now takes 2x FONT3 (70 px, box x44-136) and
  `tests/test_gfx_freeplay.py::test_no_word_is_silently_clipped` pins ink==canvas for all six words
  (the other five were clean). Rebuild needed for `7d2545f18a` to carry it.
- **Playtest bug 5 is a gfx card, not text staging (pass 52)**: pass 51's "every banner glyph is inline
  script text" is wrong. The campaign-transition cards (f2920 キャンペーン, f3000 葉瀬中 理科室,
  f13050 ヒカルの部屋) are drawn white-on-black BG-plate signage - the named slots (`0x73FF60`/`0x70682C`
  /`0x723514`/`0x6D7B5C`/`0x7246D8`, SJIS `0x809EC`/slot `0x0E9D8`) are all spoken dialogue bubbles, and
  repointing them leaves the cards JP. cp932 `葉` exists exactly once in the whole ROM (a dialogue line),
  the cards never touch layout buffer `0x0202FA78` (zero at f2920/f3060), and at f3060 `DISPCNT=0x1640`
  shows a BG2/BG3 bottom-strip window. No banner text slot exists to fit a copy into; route to the gfx
  plate pipeline (pass-23/33/35 family): `gfx_platemap.py --sweep` at f2920/f3060/~f8800, then typeset
  CAMPAIGN / Haze-junior-high+science-room / HIKARU'S ROOM (glossary: 葉瀬中 = Haze, not HAYASE).
  Forensics `work/banners/`, `docs/passes/pass-52-the-campaign-transition-banners-are-drawn-bg-plate-signage-not-inline-script-text-2026-11-26.md`.
- **Redraw attempt: cards are self-contained HG01+HG04 strips on a high VRAM tile base (pass 53)**:
  the campaign cards are their own `HG01[30x2]=240x16` map + adjacent `HG04` glyph atlas (katakana/kanji
  baked per card, NOT the shared story font) - same family as pass-23 title banners. Campaign-entry label
  strips found at `0x99f4b0`/`0x99f8c8`/`0x99fb60` (atlases `0x99f950`/`0x99fbe8`); the per-scene card
  strips are NOT yet isolated (atlaslive at f3060/f8800 only sees the room backdrops). No stage shipped:
  these strips load at a VRAM tile base >`0x3FF`, so the 10-bit BG map index wraps and `hgbank` blanks
  them - the redraw needs `gfx_hg04plate` SPEC rows with high-base tile handling + plate-core
  `check_shared_blocks`, after the scene-card carriers are pinned at the card-in frame. Width is not the
  limit (240px strip fits `CAMPAIGN` / `HIKARU'S ROOM` / glossary `Haze junior high`+`science room` with
  margin). Forensics `work/banners/`, `docs/passes/pass-53-campaign-card-redraw-the-cards-are-self-contained-hg01-hg04-strip-plates-on-a-high-vram-tile-base-2026-11-26.md`.
- **The campaign cards share one 34-map glyph tile pool, so paint is clone-repoint not SPEC (pass 55)**: the
  entry-label strips `0x99f4b0`/`0x99f8c8`/`0x99fb60` reference u16 cells 448-503, whose `base=flags//32`
  (adjacency, 960/992) goes NEGATIVE - the real glyph pool is VRAM tile 448 (byte 0x3800), 8bpp blocks of
  the SHARED atlas `0xF577D0` (adj map `0xF57310`), and 34 `HG01` maps reference tile range 448-474 (the
  label strips + all per-scene card strips + room backdrops). In-place paint fails `check_shared_blocks`
  (pass-50 smear). Safe redraw = tile-pool-aware parse + block-clone + cell-repoint (a `plate_core` feature,
  not a SPEC row); not landed this pass. Width not the limit. Carrier pinned; queue's card words share this
  prerequisite. `docs/passes/pass-55-the-campaign-card-glyph-pool-is-one-tile-pool-shared-by-34-bg-maps-so-in-place-plate-paint-smears-2026-11-26.md`.
- **Campaign card mechanism cracked - per-card free atlas, repoint is local not all-34 (pass 56)**: the strip's
  OWN adjacent `HG04` (`bpp=8`) is its glyph set read as 4bpp (an 8bpp block = 2 4bpp tiles; `blocks*2 ==
  distinct cells` for all three strips), DMA-loaded at VRAM tile 960/992 which ZERO maps reference. Safe repaint
  = overwrite that free per-strip atlas + repoint the strip's cells `448+k -> 992+k` (the shared pool at 448 stays
  for the other maps). The plate_core feature = tile-pool-aware parse (8bpp-read-as-4bpp when `tile-base<0`) +
  cell-repoint + `check_shared_blocks`; pass-23 `repaint`/`grid_fit` reuse once cells point at the own atlas.
  Still to pin: card->map identity at f2920/f3000/f13050 + typeset ink/palette. Mechanism proven (`work/banners/
  atlg_0x*.png`), no stage shipped. `docs/passes/pass-56-the-campaign-strip-own-adjacent-8bpp-atlas-read-as-4bpp-is-its-glyph-set-and-loads-at-free-tiles-960-2026-11-26.md`.
- **Campaign scene-transition titles are standalone HG05 OBJ sprite art, pinned per card (pass 57)**: the big
  bottom-strip title (葉瀬中 理科室 / ヒカルの部屋 / キャンペーン) is NOT the pass-55 BG glyph pool and NOT inline
  text (repointing the six pass-51 dialogue slots and patching them = diffpx 0 at f2920/f3000/f13050). objmap on
  the current-build f13050 dump pins ヒカルの部屋 = obj#37/38/39 box(136/104/72,128) 32x16 4bpp OBJ-pal2 prio0, ROM
  runs 0x991d78/0x991e78/0x991f78 inside standalone `HG05@0x991d50` (no HG02 pair); each run is unique in ROM and
  copies verbatim ROM->VRAM, so the title repaints in place (pass-56 clone/repoint NOT needed; shared-check clean).
  Paint pending: drive the HG05 payload through `gfx_hg05plate` per-object tile decode + pal2 ink (a global
  row-major canvas mis-ordered the glyphs), verify on the cold-boot frame the dumps came from. `docs/passes/pass-57-the-campaign-scene-transition-title-is-hg05-obj-sprite-art-per-scene-not-a-bg-pool-carrier-pinned-at-f13050-2026-11-26.md`.
- **Two campaign scene-transition cards SHIPPED as HG05 OBJ paint; キャンペーン routed (pass 58)**: stage
  `patches/gfx_campaign_titles.tsv` (108 rows/1096 B, text row g15) paints ヒカルの部屋 -> **HIKARU S ROOM**
  (objs 0x991218/318/418, live f13050) and 葉瀬中 理科室 -> **HAZE JH - SCIENCE ROOM** (objs 0x991d78/e78/f78,
  f3000) - standalone `HG05` 32x16 4bpp OBJ, pal2, ink nibble 15, per-object 4x2 row-major house caps; each run
  unique in ROM (no clone/repoint). Built image (sha1 513173be): both cards EN + kanji-free, **title/menu/freeplay/
  name_entry 0 px**. House GLYPHS has no apostrophe -> HIKARU S ROOM. Card 3 (f2920 キャンペーン top-left) is BG
  from shared pool `HG04` 0x99C2E0 (34-map shared, smears) -> the pass-56 tile-pool clone/repoint feature, routed.
  `docs/passes/pass-58-campaign-scene-transition-cards-hikaru-s-room-and-haze-jh-science-room-ship-as-hg05-obj-paint-2026-11-26.md`.
- **The stone browser's last three words are painted (pass 35)**: 対局用 -> **FOR PLAY**,
  装備中 -> **EQUIP**, 玄武..麒麟 の碁石 -> **GENBU/SEIRYU/SUZAKU/BYAKKO/KIRIN SET**, one new
  stage `patches/gfx_collection_objs.tsv` (9 runs, text row g14). objmap at f5600 pinned the
  live rows (HG02 x/y are group-relative - pass 33's blocker), and `gfx_hg05plate`'s BANDS
  grew per-item boxes so a word can span mixed-height items while the pair's underline-bar
  items stay byte-identical. 装備中's carrier: not an OBJ pair - the panel plate itself
  (`0xEC6E20` map + `0xEC6FD0` atlas, `gfx_hg04plate` SPEC; the `0xECD640`-`0xECD9E0` windows
  are the icon pairs riding over it); block budget leaves 32 usable px on the tab, so EQUIP,
  not EQUIPPED (47 px at 1x caps). The same plate/pairs back the effect editor's panel - the
  words read there too; guards 0 px at f2400/f3450/f3600. Battery: the `collection` f5700 row
  gains 1,482 px at x[143,216] y[24,76], no other row moves.
  `docs/passes/pass-35-stone-browser-tabs-and-set-titles-for-play-equip-genbu-set-the-bands-per-item-path-2026-11-26.md`.
- **The plate-repaint cluster is one deep core now (pass 37)**: `tools/shared/tools/plate_core.py` holds the
  shared contract (blank-to-face fill helpers, the three typeset rules incl. the pass-31 pill
  advances, modal-ink selection, `check_tables`/`check_slack`/`check_shared_blocks` validation,
  the run-merged stage-TSV writer); `gfx_hg04plate` / `gfx_hg05plate` / `gfx_nameblob` keep their
  CLIs and tables and became carrier adapters. All 13 shipped gfx stages regenerate
  **cmp-identical** from the base ROM (collection-objs via the documented two-tool rows path);
  `gfx_matchbars`/`gfx_nameentry_gender` restaged with tool-emitted headers - data rows
  byte-identical. New `tests/test_plate_core.py` + `tests/test_gfx_nameblob.py`; the two old
  plate tests pass unmodified.
  `docs/passes/pass-37-the-plate-repaint-cluster-deepens-one-plate-core-three-thin-carrier-adapters-2026-11-26.md`.
- **Engine patch e04 fixes the story printer's `①`/`②` name tokens (pass 36)**: the expander at
  `0x080409B4` forced the first TWO bytes of every `①`/`②` expansion into one CJK-shaped u16 record
  (`" kun"` -> `0x206B`, `Konami` -> `0x4B6F`; 12-px advance, no tile, whole line shifted), because
  unlike `③④⑤` the `①`/`②` branches jumped to the wide writer `0x08040A8E` instead of back to the
  layout loop head `0x08040B28`. Two branch retargets (`patches/code_honorific.tsv`, `0x409D4`/`0x409EE`)
  make the loop classify the first glyph, so ASCII packs per byte and CJK stays pair-packed; JP
  layout-buffer dumps and shots are byte-identical, and the confirm dialog / ladder / rankrec /
  freeplay / menu battery rows are 0 px. Campaign story f4720 now reads `both Mitani-kun and コナミ kun`
  (was `コナミΞun` + a stray `w`). Decode `docs/re/engine-patches.md` e04, proof `work/honorific/`,
  `docs/passes/pass-36-the-story-printer-name-token-expander-now-packs-half-width-pool-text-per-byte-engine-patch-e04-2026-11-26.md`.
- **The campaign story is proven on screen end-to-end (pass 34)**: the cold open
  (science room, f4720 of `campaign_tutorial.txt`) needs no poke - the shipped English
  renders in the blue story bubble and the layout buffer `0x0202FA78` names the live
  line (`0x702EF0`, `0x7039EC`...; marker `M<slot>` for the rest of the opening). The
  story printer's script cursors `0x0202CBB8`/`0x0202CBD8` (`docs/re/ramwp.md`) let one
  poke per run render any say record of the story streams - 20 lines proven over 7
  streams, including the pro-exam block (`712190`/`714128`/`715E10`), Sai's farewell
  (`7246A8`) and the **first-ever renders of the arcs `72EA24`/`748CB8`** (pass 30's
  "unrendered" is retired). Route `tools/routes/campaign_story.txt` + harness
  `work/campaign/layrun.py`; clip/overflow flag list empty (bubble inner ~195 px, ASCII
  advance 5.9 px, min right margin 27 px). Natural progression past the tutorial board
  still needs lesson/match play (pass 14) - untouched here.
  `docs/passes/pass-34-campaign-story-proof-the-cold-open-speaks-english-and-the-two-arcs-render-for-the-first-time-2026-11-26.md`.
- **The campaign story / tutorial dialogue is extracted and repointable (pass 16)**: pass 14's
  "no slot string in the ROM at all" was a record-pass limitation, not an engine one - the blue
  bubble, the purple commentary bubble, the lesson label box and the two small pools are all
  pointed at by ordinary `0x08000000|offset` slots inside **script streams** (`0x700000`-`0x7DFFFF`,
  opcode-tagged u32 records, `0x54` say-text / `0x63` label, string NUL-terminated with `0x81AB`
  breaks and a measured-width wrap - `docs/re/text.md` "Phase-4 remainder"). 99 new `text/` streams,
  5,944 `inline` slots / 5,557 strings / 200,781 B; `reassemble` byte-exact **213/213**, `coverage`
  still 0 unaccounted. Insertion needs **no engine hook**: one `textins` override line put
  **TSUTSUI!** in the story bubble, shot-proven (`work/inline/`, JP f4835 vs scratch f4835; typewriter
  reveal works for ASCII - `TSUTS` at f4805). Bubble budgets measured in pass 18: story bubbles 26
  half-width cells a line (the box height follows the loaded string), lesson-screen bubbles 22 with
  mid-word engine breaks, the label box 10. 5,737 of the 5,944 inline slots carry English (passes 18, 20, 21, 22, 24, 25, 27).
- **English text (batches 1 + 2a + 2b + 3a + 3b + 3c + 3d + 3e + 3f + 3g + 4, passes 13-14, 18, 20, 21, 22, 24, 25, 27-28)**: `text/EN/slots.tsv` holds
  7,295 English slot rows (7,373 lines). Pass 13 added the 557-line tutorial/analysis block `75C600`-`77FDE0`, the
  life-and-death words `7BEC10`, the tutorial commentary stream `7BECC4`, the effect-line names
  `6F74C4` and the leftovers pass 12 listed; pass 14 closed `6F7320` (105 FX asset names inside
  their JP-line budgets against the 8-cell name box). **Pass 18 opened the story: 711 `inline`
  rows** - the 理科室 / Hikaru-room / Sai dialogue (`702B48`, `704C7C`, `706490`), the insei-league
  and pro-exam arcs (`707D70`, `709974`, `70A5F4`, `70CCE0`, `70FF2C`, `710F50`), the tutorial
  lessons (`7A5844`, `7A6AB4`, `7A8AA4`) and the problem-course briefing (`6DF5CC`) - shot-proven in
  English on `campaign_tutorial` (blue bubble over three rows, `1-1 / What is Go`, `1-2 / Surround`).
  g1 reuse across that corpus is only 3.4% - the campaign story is game-2-specific; 12 rows adopt
  g1 wording and 11 keep the repo's `Thank you for the game.` (deviation logged in pass 18).
  **Pass 20 added 754 more `inline` rows** - the whole of stream `7808E0`, the problem-course quiz
  narration (atari/ladder/snapback/life-and-death A-C problems); g1 reuse 0 (game-2-only strings),
  vocabulary still g1-aligned; enwidth-inline 0 flags. `702B48`/`704C7C` are fully closed.
  **Pass 21 added 1,016 more `inline` rows** - the server-mode story arcs `72EA24` (birthday / Ki-in tour /
  pro-exam talk) and `748CB8` (the ホン・スヨン arc at the Go parlor), and the label pool `687404` closed as 73
  translated + 35 kept-JP (digits, kanji counters, 洪秀英) by controller ruling. Staff credits romanised here
  (ruling override of decisions.md #11 for that pool); 11 pool labels run over their unmeasured JP-column
  budget, logged. g1 overlap 1 string, reused verbatim; enwidth-inline 0 flags over `700000`-`7DFFFF`.
  **Pass 22 added 888 more `inline` rows** - `71C678` (the pro-exam finals calendar), `73C808` (the Go Festival,
  Nase's birthday and the Ochi arcs) and `754EC4` (the town / Ki-in outing and Go-parlor encounters): all three
  streams closed whole. 48 JP strings of the batch reused wording already shipped in earlier streams (the pass-21
  encounter lines); g1 overlap 2 rows, both "I lost."; enwidth-inline 0 flags over `700000`-`7DFFFF`.
  **Pass 24 added 796 more `inline` rows** - the study-group audition and the Morishita-house block (`7258A0`, `729BA0`,
  new names 冴木 Saeki and しげ子 Shigeko) and four lesson screens (`7B24C4` 2-1 Atari, `7C6284` 3-2 stone movement,
  `7CDE94` 3-4 making territory, `7D46B4` 3-6 ending the game): all six streams closed whole. Lesson rows budget at 22
  cells and lesson title rows at the JP's own row count; 44 rows (17 unique JP) reused wording already shipped, all
  verbatim; g1 overlap 0 strings; enwidth-inline 0 flags over `700000`-`7DFFFF`.
  **Pass 25 added 784 more `inline` rows** - ten more `700000`-`7DFFFF` streams (`746290` the Go-lecture
  corner and Ogata's Festival challenge) closed whole, the lesson band 3e had left open (`7AAD40` 1-4 who wins,
  `7B03A4` 1-6 ko and seki, `7B5A44` 2-2 ladder, `7B81A4` 2-3 snapback,
  `7BC694` 2-5 living, `7BEC80`/`7C0A10` 2-6 titles, `7C3384` 3-1 opening, `7CA994` 3-3 middlegame, `7D0FB4` 3-5
  endgame) and the eighteen problem-course streams holding briefings `1-24`-`2-30`: thirty streams closed whole.
  New names 緒方 Ogata and 芦原 Ashihara; 65 rows (28 unique JP) reused shipped wording verbatim; g1 overlap 3
  strings, all shipped wording; enwidth-inline 0 flags over `700000`-`7DFFFF`.
  **Pass 27 added 766 more `inline` rows** - the `71xxxx` pro-exam qualifier block (`712190` `714128`
  `715E10` `717A7C` `7193E8` `71AC60`, days 1-5 + the pass/fail talks), Sai's farewell and the finals
  results (`7246A8` `7234D4`), the Ogata challenge match (`74775C`), the capture-course briefings
  `1-01`-`1-23` (`75CD30` `7616CC`), the last two lessons (`7AD3C4` 1-5 Alive/Dead, `7BA184` 2-4 Net),
  and the `6xxxxx` menu / link / options mid band (14 streams) - 27 streams closed whole. New glossary
  rows 虎次郎 Torajiro, ゲタ = net (g1's term), 外来 = outsider; 118 rows (55 unique JP) reused shipped
  wording; g1 overlap 2 strings verbatim (`Record this game?`, and the one exact `Mwahahahaha!` laugh
  row against the shipped Tsubaki `Gwahahaha!`).
  **Pass 28 added 152 `inline` rows and closed the last deferred band** - every open `inline` row below
  `0x100000` (187 rows in 21 streams, 15 already shipped by batch 1), measured on the cold match-result
  screen (`freeplay_resign.txt` f7800): the result-word pool `016EF4` (the winner line is *two* fragments,
  colour then win word - `B ` + `+Res`), the record rows `02DC8C`/`0357E0` (`B +Res` as one string), the
  standings rows, the score-analysis and file-list tables, and the `MOVE %4s` literal `0x016EEC` the panel
  reads. Two engine rules found and now pinned by tests: that panel *drops* a fragment placed at an odd ROM
  offset, and a 1-byte first fragment swallows the fragment after it - so `textins` halfword-aligns every
  string and the colour words ship as `B ` / `W ` with their space intact.
  Open now: 40 `6D7774` control-byte stubs, 3 rows the JP ROM ships in English, and 56 inline rows with no
  EN line in 11 streams - the 35 kept-JP label-pool rows of `687404` (洪秀英 + the digit/counter tokens) and
  the 21 low-band rows the gate names exactly (`LOW_KEEP` in `tests/test_enwidth.py`: 12 format/padding
  strings the engine composes itself, 9 digit/dash glyph tables and the name-entry keyboard palette).
  Everything in `700000`-`7DFFFF`, the `6xxxxx` mid band and `<0x100000` speaks English.
  Gates green: `tools/enwidth.py`, `--inline` (0 over-budget over `700000`-`7DFFFF`),
  `pytest tests/test_enwidth.py`, `tools/g1align.py`.
- **The campaign tutorial and the FX collection are reached cold (pass 14)**:
  `tools/routes/collection.txt` (マネージメント -> 碁石コレクション -> the EFFECT EDITOR,
  f2400 / f3450 / f5700) and `tools/routes/campaign_tutorial.txt` (キャンペーン -> ニューゲーム
  -> the story rooms, the practice goban, the lesson label box, f4720-f22320); both carry frame
  maps and both have `tools/qa_tour.py` rows (`collection`, `campaign_tutorial`). Every screen
  there is baked tile art or unextracted text, so no English renders on them - and the effect
  editor's 8-cell FX list is empty because a fresh SRAM has collected no FX, which is why the
  105 new name rows are gated but not yet shot-rendered. `tools/scenewalk.py` (new) cuts a long
  route to one shot per distinct screen.
  `docs/passes/pass-14-campaign-tutorial-and-fx-collection-routes-proven-2026-11-25.md`.
- The old ruling "no translation until tools/knowledge are done" is spent; Phase 0 done;
  **Phase 1 done for every reachable screen** - text architecture (pass 01), graphics-text survey with the
  record-pairing rule cracked (pass 04, `docs/re/graphics.md`). Phase 2 in progress: every main-menu screen
  is reached cold - menu/Management/options/records plus the mode entries `champion.txt` (キャンペーン),
  `freeplay.txt` (フリー対局), `server.txt` (サーバイバル) - and name entry is skipped by the one-poke
  warp `warp_menu.txt` (`--poke 800:0x0202A9A8:6`, phase word found by `tools/ramphasehunt.py`).
  `docs/passes/pass-05-modes-routes-and-menu-warp-2026-11-25.md`.
- **Inside フリー対局 is reached cold too** (pass 11): `freeplay_game.txt` runs ニューゲーム ->
  opponent and rules setup -> the live goban with the start-of-match dialogue;
  `freeplay_menu.txt` opens the SELECT action menu; `freeplay_resign.txt` (投了) reaches the result
  screen; `freeplay_quit.txt` (中断) auto-saves and backs out to the main menu - none needs SRAM.
  The dialogue boxes are measured: the bottom one is 26 tile columns (inner 204 px) and the engine's
  full-width SJIS pitch is ~11.5-12 px, so **18 full-width cells a line** is the width budget for the
  `0x6B26A0-0x6DE454` dialogue block; the ten in-match menu buttons are tile art, not text.
  `docs/passes/pass-11-in-match-routes-and-dialogue-box-widths-2026-11-25.md`.
- **The shared tool package is in use**: submodule `tools/shared` -> `github.com/gdubois/gba-re-tools`
  holds 26 game-agnostic tools at `tools/shared/tools/<name>.py` plus their logic tests, and the seam
  tool `tools/shared/tools/coupling.py`. This repo's seam inventory `docs/re/seam.tsv` and the per-tool
  stay verdicts `docs/re/tool-seam.md` moved out of the package into this repo (pass 46, proven
  byte-identical); `hikaru`'s inventory is still pinned in the package, handed off to that repo. Repo
  tools reach the package with `sys.path.insert(0, os.path.join(TOOLS, "shared", "tools"))`; the
  generic-classed tools that stayed here and the reason for each are listed in `docs/re/tool-seam.md`
  and `docs/passes/pass-03-...-2026-11-25.md`.
  Ruling `docs/decisions.md` 12; `AGENTS.md` Paths carries the numbers.
- Nothing is patched: `build.py` is an identity build, `patches/` is empty, `GFX_STAGES` is `()`,
  `docs/text-index.tsv` has 7 open rows.
- Proven at seeding, don't re-prove it:
  - `python3 -X utf8 build.py` accepts the pinned dump (`tools/check_rom.py`) and writes
    `build/Hikaru no Go 2 (English).gba` whose sha1 equals the base ROM's `c2ba3a59…22869908` (identity),
    plus the `.sha1` sidecar QA tools check.
  - The headless harness boots this ROM: `tools/mgba_run.py "rom/Hikaru no Go 2 (Japan).gba" --frames 4000
    --route tools/routes/boot.txt --shot 3600` runs and writes frames. f300 is the KONAMI/copyright splash,
    f3600 is a sky transition - **`boot.txt` is game 1's key sequence and does not reach this game's menu**.
  - `python3 tools/skill.py` prints this repo's vendored skill; `python3 -X utf8 tools/textindex.py --check`
    is clean on the empty catalogue; `python3 -X utf8 tools/shared/tools/coupling.py` measures the tool layer.
  - Mesen smoke on the identity build: `python3 -X utf8 tools/smoke.py --smoke` -> `smoke ok: final frame has
    content`, exit 0 in ~17 s (`work/qa/smoke/`). `python3 -X utf8 tools/check.py` is green: 52 passed,
    12 skipped (the skips fixture on the absent game-1 dump).
  - The commit gate works: a canary failing test made `git commit` exit 1 with `pre-commit: check failed:
    python3 -X utf8 tools/check.py`; deleting it let the commit land. `core.hooksPath = tools/hooks` is set.
- Dump facts (`tools/romkin.py`; write-up `docs/re/kinship-with-game1.md`): header `HIKARUNOGO2` / code
  `AKEJ` / maker `A4`, 16 MB; SJIS text, 13169 distinct runs of >= 4 multibyte chars spanning
  `0x2050-0xfb3b6f`; 103184 aligned u32 pointers, 11935 of them landing on SJIS lead bytes; `HG` container
  families `HG01` 276, `HG02` 1333, `HG03` 590, `HG04` 285, `HG05` 1333, `HG06` 941; 310136 B of `0x00`
  free at the tail (14 % of the cart is `0x00`/`0xFF`).
- Settled in pass 01, don't re-derive it: SJIS + NUL pools, `0x81AB` = line break; text banks `0x700000`-`0x7D0000`
  (bulk), `0x6B0000`-`0x6DA000`, `0xF00000`-`0xFB4000`; 6882 pointers at run starts, 101 contiguous tables with
  1104 slots (`docs/re/text-tables.tsv`), the rest in code literal pools and stride-8..0x58 records; free space =
  310,136 B zero tail at `0xFB4488` + small `0x1E60` runs near `0xE1A000`, no 0xFF cave >= 2 KiB; HG03/HG04 parse
  unchanged, HG02/05/06 do not, `hgmap.py`'s table has no twin; LZ77 present (2136 blocks, 63,273 B); the
  name-entry atlas is HG04 `0xF447D0` (740 bpp=8 tiles) with HG03 palettes `0xF44164`/`0xF441B4`; routes
  `title.txt` and `name_entry.txt` are proven cold (the title wants two START presses).

## Done

- **Rank-records name field widened (first engine patch), 2026-11-25** - entry:
  `docs/passes/pass-17-rank-records-opponent-names-the-cap-was-a-record-layout-not-a-cell-count-2026-11-25.md`.
  The 13-character limit on the 成績管理 VS rows was the 24-byte row record's layout (name at
  `+0x08`, opponent id byte at `+0x15`), not a composer cell cap: `patches/code_rankname.tsv`
  bounds the copy to 14 bytes, moves the id to `+0x04` and the win count to `+0x06`, and fixes the
  two readers (`0x2DC44`, `0x2DC76`). Names now render to the row's 72-px field; `docs/re/engine-patches.md`
  is the new engine-patch write-up, catalogue row `e01`.
- **Inline story / label streams extracted + the bubble speaks English, 2026-11-25** - entry:
  `docs/passes/pass-16-inline-story-and-tutorial-streams-extracted-bubble-speaks-english-2026-11-25.md`.
  `tools/textex.py` inline pass (opcode-operand / short-table / code-literal acceptance rules),
  99 stream TSVs, 213/213 byte-exact, coverage 0 unaccounted, `tools/ramwp.py` read-watchpoint
  proof of the stream fetch (`0x03B700`) and the glyph composer (`0x0408F0`).
- **Coordinator: build wired for gfx stages, 2026-11-25** (no pass file; part of pass 15 landing).
  `build.py` now applies `GFX_STAGES` (drift + write-range asserts, ported from `../hikaru/build.py`);
  stage 1 = `patches/gfx_matchbars.tsv` (pass 15 bars). Build == pass-15 scratch byte-identical; battery
  16 rows: only `freeplay_menu` DIFF (3594 px, the bars), rest SAME; smoke `ok: final frame has content`.
- **Phase 0 (scaffold), 2026-11-25** - entry: `docs/passes/pass-00-seeded-from-game-1-2026-11-25.md`.
  Dump pinned in `rom.sha1`; identity `build.py`; pytest gate `tools/check.py` wired to
  `tools/hooks/pre-commit`; skill vendored under `.agents/skills/`; tool layer, process docs and glossary
  copied from `../hikaru`; `docs/text-index.tsv` seeded with its header and 0 rows; `patches/README.md`
  documents what lands there.

- **Shared tool extraction (ruling 12), 2026-11-25** - entry:
  `docs/passes/pass-03-shared-tool-extraction-landed-2026-11-25.md`. 25 tools moved into
  `tools/shared/tools/`, every caller here updated, `tools/check.py` green after the cut.
- **Phase 1 survey + pairing rule + menu route, 2026-11-25** - entry:
  `docs/passes/pass-04-pairing-rule-graphics-survey-menu-route-2026-11-25.md`. `tools/hgptrscan.py`,
  `tools/hgbank.py`, `tests/test_hgbank.py`, `tools/routes/menu.txt`.

- **QA tour retargeted to game 2, 2026-11-25** - entry:
  `docs/passes/pass-06-qa-tour-retargeted-to-game-2-2026-11-25.md`. `tools/qa_tour.py` `SCREENS`
  rewritten to 12 game-2 screens (all sheet-proven cold in `work/qa/tour_jp/`), new
  `tools/routes/confirm_dialog.txt`, per-screen `--poke` specs (`menu_warp`) and shot-past-route
  idling in the runner; `qa_shots.py` unpacks the 4-tuple and forwards pokes.

- **Phase 4 text corpus (101 conversation tables), 2026-11-25** - entry:
  `docs/passes/pass-07-phase-4-text-extraction-corpus-2026-11-25.md`. `tools/textex.py
  extract|reassemble` + `text/` (101 TSVs, `CONTROL.md`): 1,104 slots / 1,092 strings, round-trip
  byte-exact on **101/101** tables, pinned by `tests/test_textex.py`.

- **Phase 5 marker - the text->screen loop is closed, 2026-11-25** - entry:
  `docs/passes/pass-08-phase-5-marker-insertion-the-text-to-screen-loop-2026-11-25.md`.
  `tools/textins.py` + `text/EN/slots.tsv`: the confirm dialog's record-embedded slots
  `0x6FB608`/`0x6FB60C` repoint to YES/NO cp932 strings placed in the `0xFB4488` tail; the
  `confirm_dialog.txt` shot at f1010 on the scratch visibly reads YES / NO; pinned by
  `tests/test_textins.py`.

- **Phase 4 extension - record pass, 2026-11-25** - entry:
  `docs/passes/pass-09-phase-4-extension-the-record-pass-2026-11-25.md`.
  `tools/textex.py` record pass + `coverage`: the 8,898 B pad universe decomposes
  to 5,542 B rec-claimed + 2,127 B zero + 428 B record cross-pointers +
  801 B binary pad + **0 unaccounted**; 13 new `text/` streams, 332 `rec`
  slots / 296 strings;
  reassemble byte-exact **114/114** streams (`tests/test_textex.py`).

- **English batch 2a - opponent-dialogue block, 2026-11-25** - entry:
  `docs/passes/pass-12-english-batch-2a-the-opponent-dialogue-block-2026-11-25.md`.
  All 527 translatable slots in `0x6B26A0-0x6DE454` (33 tables + the record streams
  inside the block) appended to `text/EN/slots.tsv`; new column-budget gate
  `tools/enwidth.py` + `tests/test_enwidth.py` (0 over-budget lines in the block);
  game-1 alignment per controller ruling (10 shared sentences, 8 adopted verbatim,
  1 budget exception `0x6C1CD4`); scratch overlay cp932-clean, reassemble 114/114.
- **English batch 2b - the tutorial / analysis block, 2026-11-25** - entry:
  `docs/passes/pass-13-english-batch-2b-the-tutorial-analysis-block-2026-11-25.md`.
  557 lines appended (49 named tutorial tables + `7BEC10`/`7BECC4`/`6F74C4` + the pass-12
  leftovers); new pytest gate `test_tutorial_block_within_budget` (0 over-budget, every block
  slot overlaid); game-1 wording reused (`正解です。` -> `Correct.`), one budget exception
  (`0x7C09D0`); remainder enumerated exactly (149 rows, 4 tables); overlay cp932-clean,
  reassemble 114/114.

- **In-match routes + dialogue box widths, 2026-11-25** - entry:
  `docs/passes/pass-11-in-match-routes-and-dialogue-box-widths-2026-11-25.md`. Four routes
  (`freeplay_game.txt` / `freeplay_menu.txt` / `freeplay_resign.txt` / `freeplay_quit.txt`) prove the
  フリー対局 match end to end, cold and with fresh SRAM: setup screens, the live goban, the start
  dialogue, the SELECT action menu (ten tile-art buttons; its description box is table `0x6CF840`),
  resign -> result screen, 中断 -> auto-save -> ファイルセレクト -> main menu. Box widths measured off
  the shots (bottom dialogue 26 columns / 18 full-width cells a line, speech bubble 17.25 x 4.5 tiles);
  `tools/qa_tour.py` `SCREENS` is 16 rows and the full `work/qa/tour_jp` run is green.

## In progress
- **Extraction pass complete** (both repos + submodule, gates green: hikaru 118/5, hikaru2 57/12).
  25 tools at `tools/shared/tools/<name>.py` (runtime re-proved here: `hg03.py list`, and `mgba_run.py`
  + `--dump palette` writing a full 1024 B with the shim resolved from cwd). Seam re-measured:
  hikaru2 109 tools / 17 generic stayed; AGENTS.md command paths already name them; the moved/stayed
  inventory is in `tools/shared/README.md`. Nothing pushed anywhere (user's say-so needed).
- Proven cold routes now: `title.txt`, `name_entry.txt`, `menu.txt` (main menu),
  `confirm_dialog.txt` (name-entry confirm dialog), `mgmt.txt` (Management submenu),
  `rankrec.txt` (成績管理), `options.txt` (オプション, incl. the KEY CONFIG screen),
  `champion.txt` (キャンペーン entry), `freeplay.txt` (フリー対局 entry), `server.txt`
  (サーバイバル entry), `warp_menu.txt` (main menu via `--poke 800:0x0202A9A8:6`, skips the
  name-entry dance), and the in-match set `freeplay_game.txt` (setup -> live goban + start dialogue),
  `freeplay_menu.txt` (SELECT action menu), `freeplay_resign.txt` (投了 -> result screen),
  `freeplay_quit.txt` (中断 -> save -> ファイルセレクト -> main menu).

## Next
The standing plan (measured, in dispatch order - detail in pass 62 "What is left"):
1. **In-match rules-panel family** - the last graphics cluster: value rows
   `0x834B08/0x834E88/0x835048/0x835208/0x8353C8/0x838068/0x83C728/0x83C8E8/0x83CD68` are engine
   composites of 16x8/8x16 OAM pieces (`work/gfx/p60/o2600.bin`) - needs a piece-geometry pass in
   `gfx_hg05plate`; carries the 4th tab-strip copy (`0xCA99B4` item 17). Survey 2026-11-27: in-match
   OPTIONS closes the menu to the goban and opens no panel - the panel's opener is unidentified.
2. **Campaign label pools** `0x99C2E0` (199 blocks) / `0x98DE78` / `0x993A78` (HG04, JP, no stage):
   colours are not BG pal0 (a `hgscan --pal` crop from the f2200 dump is mush - verified); learn the
   live bank the pass-59 way (plate x shot pairing), then the `gfx_hg04plate` SPEC chain.
3. **4bpp adjudication**: re-render `work/hgscan` whole-dump with the fixed HG05 base/plane
   (package `a4ff287`) + burned offsets, then read the 1,455 pass-60 unreadables. Cheap
   prerequisite: `hgscan --pal-bank N` (or per-record palettes) in the package.
4. **Text: the translation queue** - t01's 101 tables + the 5,557 `inline` rows in `text/` await
   English copy (translator batches + `docs/reviewer-brief.md` review; `tools/textins.py` repoints
   mechanically). Extraction itself is done (213/213 byte-exact); `t03` stays `nothing`.
5. Small debts: `smoke.py`'s first-flag-is-the-ROM-path fix owed to game 1. (`Sumikoro Shini`
   display form: **done** 2026-11-27 - see Open bugs, TRANSLATION-RULES ladder applied.)

## Open bugs
- RESOLVED (2026-11-27, TRANSLATION-RULES 1+2 applied): the name slots in `text/EN/slots.tsv`
  (table 6873E4) are Western order - `Hikaru Shindou`, `Yoshitaka Waya`, `Yuta Fukui`, `Asami Nase`,
  `Kosuke Ochi`, `Akira Touya` (all <=14 glyphs) - and the two that cannot fit take ladder rung 2:
  `Sumikoro` and `Tatsuhiko`. Proven on the RECORDS screen, `rankrec.txt` f2550
  (`work/qa/p63/rankrec_en.png`); smoke ok on the rebuild. The engine fix (pass 17
  `patches/code_rankname.tsv`) stands. Measurements: `docs/re/engine-patches.md`.
- Match-result name rows: fixed at the engine in pass 32 (`patches/code_namechain.tsv`) - the panel prints
  `Shindou Hikaru` and `コナミ` whole. Hop 2 was the *match struct* `0x020200A0` (name pair `+0x50`/`+0x5C`),
  not the `0x02020884` snapshot pass 29 named: name1 grew in place, name2 moved to the dead gap at `+0x40`
  and the three chained pointer computes followed; hop 3 (the record `0x020280D4`, `+0x24`/`+0x30`) took the
  four `adds` immediates into `+0xA0`/`+0xB0`. The in-match plate at f6200 also lost its junk glyph
  (row 394 -> 341, now byte-equal to JP there). Hop 1 - the `0x0201B708` freeplay list - is deliberately
  not patched: `u32 rating + name[13] + 3 id bytes` equals the `0x14` stride exactly and the block is the
  EWRAM image of a SRAM save block, and no proven screen draws those names. Decode: pass 32.
- Freeplay-list names (hop 1, pass 32): the 13-byte field stays clipped in save data. If a screen ever
  draws it, the fix is a save-format change (`0x14` -> `0x18` stride, block 516 -> 612 bytes, existing
  saves need migration), not a stage patch.

## Pass log
One file per entry, listed below; `grep -rn "pass 49" docs/passes/` finds one by number. A new entry is a new file (heading slugged, lowercase) plus its line here - `python3 tools/splitstatus.py --check` fails on a file that is missing from the list or missing from disk.

- docs/passes/pass-00-seeded-from-game-1-2026-11-25.md
- docs/passes/pass-01-phase-1-recon-text-atlases-routes-2026-11-25.md
- docs/passes/pass-02-shared-tool-package-seeded-seam-measured-2026-11-25.md
- docs/passes/pass-03-shared-tool-extraction-landed-2026-11-25.md
- docs/passes/pass-04-pairing-rule-graphics-survey-menu-route-2026-11-25.md
- docs/passes/pass-05-modes-routes-and-menu-warp-2026-11-25.md
- docs/passes/pass-06-qa-tour-retargeted-to-game-2-2026-11-25.md
- docs/passes/pass-07-phase-4-text-extraction-corpus-2026-11-25.md
- docs/passes/pass-08-phase-5-marker-insertion-the-text-to-screen-loop-2026-11-25.md
- docs/passes/pass-09-phase-4-extension-the-record-pass-2026-11-25.md
- docs/passes/pass-10-english-batch-1-slot-overlay-2026-11-25.md
- docs/passes/pass-11-in-match-routes-and-dialogue-box-widths-2026-11-25.md
- docs/passes/pass-12-english-batch-2a-the-opponent-dialogue-block-2026-11-25.md
- docs/passes/pass-13-english-batch-2b-the-tutorial-analysis-block-2026-11-25.md
- docs/passes/pass-14-campaign-tutorial-and-fx-collection-routes-proven-2026-11-25.md
- docs/passes/pass-15-in-match-menu-bars-the-hg05-plate-redraw-pipeline-2026-11-25.md
- docs/passes/pass-16-inline-story-and-tutorial-streams-extracted-bubble-speaks-english-2026-11-25.md
- docs/passes/pass-17-rank-records-opponent-names-the-cap-was-a-record-layout-not-a-cell-count-2026-11-25.md
- docs/passes/pass-18-english-batch-3a-the-campaign-story-block-speaks-english-2026-11-25.md
- docs/passes/pass-19-menu-mode-entry-management-options-bars-the-hg05-plate-family-widens-2026-11-25.md
- docs/passes/pass-20-english-batch-3b-the-7808e0-problem-course-stream-speaks-english-2026-11-25.md
- docs/passes/pass-21-english-batch-3c-the-server-mode-story-arcs-and-the-label-pool-speak-english-2026-11-25.md
- docs/passes/pass-22-english-batch-3d-the-go-festival-the-outings-and-the-pro-exam-finals-speak-english-2026-11-25.md
- docs/passes/pass-23-title-banners-options-banner-panel-words-the-hg01-hg04-plates-2026-11-26.md
- docs/passes/pass-24-english-batch-3e-the-study-group-audition-and-the-lesson-screens-speak-english-2026-11-25.md
- docs/passes/pass-25-english-batch-3f-the-lesson-band-and-the-go-lecture-block-speak-english-2026-11-26.md
- docs/passes/pass-26-name-entry-mode-buttons-the-mode-2-bitmap-blob-2026-11-26.md
- docs/passes/pass-27-english-batch-3g-the-pro-exam-story-block-the-last-two-lessons-and-the-menu-mid-band-speak-english-2026-11-26.md
- docs/passes/pass-28-english-batch-4-the-match-result-screen-and-the-whole-low-band-speak-english-2026-11-26.md
- docs/passes/pass-29-result-panel-name-rows-the-record-chain-caps-every-name-at-12-characters-2026-11-26.md
- docs/passes/pass-30-survival-ladder-cold-route-the-dialogue-band-confirmed-the-arcs-unrendered-2026-11-26.md
- docs/passes/pass-31-name-entry-gender-toggle-boy-girl-the-selected-pill-is-the-live-obj-2026-11-26.md
- docs/passes/pass-32-result-panel-names-fixed-at-hops-2-and-3-the-hop-1-list-record-is-a-save-format-2026-11-26.md
- docs/passes/pass-33-collection-screen-and-the-survival-leftovers-the-strip-tags-are-block-budgeted-2026-11-26.md
- docs/passes/pass-34-campaign-story-proof-the-cold-open-speaks-english-and-the-two-arcs-render-for-the-first-time-2026-11-26.md
- docs/passes/pass-37-the-plate-repaint-cluster-deepens-one-plate-core-three-thin-carrier-adapters-2026-11-26.md
- docs/passes/pass-36-the-story-printer-name-token-expander-now-packs-half-width-pool-text-per-byte-engine-patch-e04-2026-11-26.md
- docs/passes/pass-35-stone-browser-tabs-and-set-titles-for-play-equip-genbu-set-the-bands-per-item-path-2026-11-26.md
- docs/passes/pass-38-the-screen-battery-gets-a-machine-baseline-qa-baseline-tsv-compared-on-every-run-2026-11-26.md
- docs/passes/pass-39-the-en-overlay-grammar-moves-into-one-module-read-slots-and-the-sanctioned-sets-2026-11-26.md
- docs/passes/pass-40-the-emulator-boot-dance-and-the-poke-grammar-fold-into-one-seam-mgba-boot-2026-11-26.md
- docs/passes/pass-41-dead-game-1-drawing-machinery-quarantined-to-worked-examples-2026-11-26.md
- docs/passes/pass-42-the-live-generic-tool-layer-moves-into-the-shared-package-2026-11-26.md
- docs/passes/pass-43-the-boot-seam-and-the-poke-grammar-move-into-the-shared-package-mgba-boot-is-gone-2026-11-26.md
- docs/passes/pass-44-the-shared-package-doc-pass-every-tool-docstring-becomes-its-interface-2026-11-26.md
- docs/passes/pass-45-one-hg-header-predicate-measured-on-both-dumps-the-untested-tools-get-package-tests-2026-11-26.md
- docs/passes/pass-46-the-seam-inventories-and-stay-verdicts-move-to-the-repo-they-measure-2026-11-26.md
- docs/passes/pass-49-the-story-printer-pages-its-bubble-instead-of-eating-the-tail-engine-patch-e06-2026-11-26.md
- docs/passes/pass-50-the-name-entry-mode-pills-were-painted-on-the-wrong-face-index-the-face-is-6-not-5-2026-11-26.md
- docs/passes/pass-47-name-entry-boots-on-the-a-z-panel-the-typed-char-table-and-the-art-object-both-default-to-alphanumeric-engine-patch-e05-2026-11-26.md
- docs/passes/pass-51-campaign-transition-cards-survey-every-banner-glyph-is-script-text-not-drawn-art-2026-11-26.md
- docs/passes/pass-52-the-campaign-transition-banners-are-drawn-bg-plate-signage-not-inline-script-text-2026-11-26.md
- docs/passes/pass-53-campaign-card-redraw-the-cards-are-self-contained-hg01-hg04-strip-plates-on-a-high-vram-tile-base-2026-11-26.md
- docs/passes/pass-54-the-remaining-jp-sweep-every-setup-screen-word-is-drawn-plate-art-not-slot-text-2026-11-26.md
- docs/passes/pass-55-the-campaign-card-glyph-pool-is-one-tile-pool-shared-by-34-bg-maps-so-in-place-plate-paint-smears-2026-11-26.md
- docs/passes/pass-56-the-campaign-strip-own-adjacent-8bpp-atlas-read-as-4bpp-is-its-glyph-set-and-loads-at-free-tiles-960-2026-11-26.md
- docs/passes/pass-57-the-campaign-scene-transition-title-is-hg05-obj-sprite-art-per-scene-not-a-bg-pool-carrier-pinned-at-f13050-2026-11-26.md
- docs/passes/pass-58-campaign-scene-transition-cards-hikaru-s-room-and-haze-jh-science-room-ship-as-hg05-obj-paint-2026-11-26.md
- docs/passes/pass-59-the-free-play-setup-bars-and-corner-tag-are-hg01-hg04-plate-carriers-not-the-hg05-label-pair-family-2026-11-26.md
- docs/passes/pass-60-hgscan-vision-audit-the-title-card-still-speaks-japanese-and-4bpp-art-does-not-render-2026-11-27.md
- docs/passes/pass-61-the-shared-layer-gains-screenprobe-tileocr-and-atlas-clone-mgba-run-warps-through-raw-save-states-2026-11-27.md
- docs/passes/pass-62-ruling-19-keeps-the-legal-blocks-japanese-and-the-new-tools-get-their-pins-2026-11-27.md
- docs/passes/pass-63-the-shared-copy-rules-grow-case-rules-and-claim-the-shipped-strings-2026-11-27.md
- docs/passes/pass-64-2026-11-28-the-t01-tail-closes-the-text-corpus-one-line-was-the-last-open-row.md
- docs/passes/pass-65-2026-11-28-the-rules-setup-value-pills-84-hg02-hg05-pairs-paint-english.md
- docs/passes/pass-66-2026-11-28-the-collection-tab-labels-ship-three-katakana-sprites-paint-outlined-latin.md
- docs/passes/pass-67-2026-11-28-the-campaign-card-prints-campaign-one-tile-base-line-was-wrong-pass-55-misdiagnosed.md
