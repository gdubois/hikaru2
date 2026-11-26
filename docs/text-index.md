# Text index

Every piece of text in the patch in one place. Source of truth: `docs/text-index.tsv`, cross-checked against the shipped patch stages by `tools/textindex.py` (run from `tools/check.py`'s pytest suite).
`RANGES` are ROM offsets in the post-text image; `*` means the whole write-set of `STAGE`. Notes are in the TSV only (`tools/textindex.py --dump ID`).

## painted (11)

ID | SCREEN | KIND | ENCODING | JP | EN | PALETTE | BOX | STAGE | RANGES | STATUS
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
g01 | name entry: male/female toggle, portrait frame, name box, keyboard panel, the kana/katakana/latin buttons, OK bar | mode-2 bitmap blit (DISPCNT 0x1740: 512x160 byte-per-pixel, no BG/OBJ tiles) | raw blob 0x812000-0x81C000 (64-byte tiles, 1 byte/px, indices 0-15); HG02+HG05 0x822FF0 = gender toggle glyphs | ひらがな カタカナ 英数字; 男 女 | HIRAGANA / KATAKANA / A-Z 0-9; BOY / GIRL | per-pixel indices; pill face 5, face highlight 6, ink 7 - only 5 and 7 are written | 88 single-cell tiles, map tools/nameentry_tiles.txt | patches/gfx_nameentry_pills.tsv | 0x814240+0x780, 0x823070+0x80, 0x823130+0xC0 | painted
g04 | in-match SELECT menu: the ten command bars | OBJ tile art | HG02 0xB736CC + HG05 0xB7376C label pair | 終局確認 投了 パス 中断 オプション 待った 検討 ヒント 地合分析 サポート | END GAME / RESIGN / PASS / PAUSE / OPTIONS / UNDO / REVIEW / HINT / SCORE / SUPPORT | modal ink index kept - label tiles are byte-identical in both highlight states (the pill behind recolours) | 18 OBJ sprites for 10 bars | patches/gfx_matchbars.tsv | 0xB7380C+0xD60 | painted
g05 | main menu: the four mode bars (also the management submenu's title bar) | OBJ tile art | HG02+HG05 label pairs 0xF71B30 / 0xF717E0 / 0xF71490 / 0xF71140 | キャンペーンモード フリー対局モード サーバイバルモード マネージメントモード | CAMPAIGN / FREE GAME / SURVIVAL / MANAGEMENT | modal ink index kept - the 12 label tiles are byte-identical in both highlight states (f2100 == the f1100 warp frame with the highlight moved; only the pill recolours) | 96 px per bar (3 x 32x16 OBJ) | patches/gfx_menu_bars.tsv | * | painted
g06 | mode entry: the NEW GAME / LOAD / LINK GAME bars | OBJ tile art | HG02+HG05 label pairs 0x8692D0 / 0x869560 / 0x8697F0 | ニューゲーム ロード 通信対局 | NEW GAME / LOAD / LINK GAME | modal ink index kept - the label tiles are byte-identical in both highlight states (the pill behind recolours) | 72 px per bar (2 x 32x16 + 1 x 8x16 OBJ) | patches/gfx_entry_bars.tsv | * | painted
g07 | management submenu: the four submenu bars | OBJ tile art | HG02+HG05 label pairs 0xF72300 / 0xF71E80 / 0xF720C0 / 0xF725D0 | 碁石コレクション 成績管理 棋譜管理 オプション | COLLECTION / RECORDS / GAMES / OPTIONS | modal ink index kept - the label tiles are byte-identical in both highlight states (f2100 == f2400 with the highlight on 成績管理) | 80 px (碁石コレクション) + 3 x 64 px | patches/gfx_mgmt_bars.tsv | * | painted
g08 | options screen: the three option bars | OBJ tile art | HG02+HG05 label pairs 0xEE219C / 0xEE235C / 0xEE26AC | 名前変更 バックアップ初期化 キー配置 | RENAME / ERASE DATA / KEY SETUP | modal ink index kept - the label tiles are byte-identical in both highlight states (the pill behind recolours) | 48 / 96 / 56 px | patches/gfx_options_bars.tsv | * | painted
g09 | mode-entry title banners (champion / freeplay / server) | BG tile art | HG01+HG04 map+atlas 0x9AF9D4+0x9AFA94 / 0x866C6C+0x866D00 / 0xE8F8FC+0xE8F990 | キャンペーンモード フリー対局モード サーバイバルモード | CAMPAIGN / FREE GAME / SURVIVAL | plate index written unchanged (11 / 15 / 15); ink = the JP glyph's own outline index (1 / 3 / 3), flat - the JP fills are dithered multi-index art; the plate's live palette was learned by pairing the composed plate with the f2200 shot | plate 176x32 (champion) / 176x24 at screen (32,21); word boxes x 23-153 / 33-145, rows 2-20 | patches/gfx_title_banners.tsv | * | painted
g10 | options screen: the title banner over the option bars | BG tile art | HG01+HG04 map+atlas 0xEE11B8+0xEE124C (8bpp) | オプション | OPTIONS | plate index 110 written unchanged; ink 97 = the JP outline (the JP fill 107 is a dithered blue, so the word is painted flat) | plate 176x24 at screen (32,20); word box x 33-145, rows 2-20 | patches/gfx_options_banner.tsv | * | painted
g11 | rank records: right-panel words under the portrait and the stat boxes | BG tile art | HG01+HG04 map+atlas 0xEDDF98+0xEDE0E8 (8bpp) | 通算成績 キャンペーン達成度 問題達成度 | TOTAL / CAMPAIGN / PROBLEM | panel index 84 (beige) written unchanged; ink 67 (orange) + outline 72 - the JP words' own indices, the same pair the panel's baked English RANK uses | panel 80x128 at screen (160,19); word bands rows 30-41 / 67-78 / 92-103, x from 3; 1x house caps | patches/gfx_rankrec_panel.tsv | * | painted
g12 | stone-browser corner tag + survival-ladder corner tag and section banners | BG tile art | HG01+HG04 map+atlas 0xEAE528 / 0xE8CDF0 / 0xE8D088 / 0xE8D82C / 0xE8E010 / 0xE8E8F4 / 0xE8F098 | 碁石コレクション サバイバル コースセレクト EASYコース NORMALコース HARDコース EXTRAコース | COLLECTION / SURVIVAL / COURSES / EASY / NORMAL / HARD / EXTRA | strip plate 12 written unchanged, ink 1 (white) flat; banner plate 15 unchanged, ink 3 (the JP outline) flat - the JP fills are dithered strips | tags 240x16, word boxes 0,0-80,16 and 8,2-64,14 = each strip's run of cells whose atlas blocks are not shared with a cell outside the word; banners 176x24, word boxes x40-128 / 40-136 / 40-112 with blank boxes x24-152 | patches/gfx_collection_banners.tsv | * | painted
g13 | survival course-select panel: the average-points label bar | OBJ tile art | HG02+HG05 pair 0xE90300 item 0, payload 0xE903A0+0x400 | 平均ポイント | AVG POINTS | item indices unchanged; body = the grey strip's own index 6, ink = the strip's modal ink 11 | 64x32 panel bar at screen (3,107); only the glyph box 6,16-58,30 in item-local px is rewritten, so the panel border, rounded ends and shading survive | patches/gfx_survival_points.tsv | * | painted

## shipped (5)

ID | SCREEN | KIND | ENCODING | JP | EN | PALETTE | BOX | STAGE | RANGES | STATUS
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
t02 | script bank B - record-embedded pointers | script | sjis | - | - | - | - | - | 0x700000+0xD0000 | shipped
t04 | pointers outside the 101 tables | script | sjis | - | - | - | - | - | 0x00D3CC+0x4,0x081600+0x3E9 | shipped
e01 | 成績管理 (rank records): the four VS rows | engine code patch | - | 5-kanji names (進藤ヒカル, 伊角慎一郎) | 14-char Latin names (Shindou Hikaru, Waya Yoshitaka, Sumikoro Shini, Fukui Yuta) | - | name ink x=48..119, row portrait object frame at x=120 (measured off f2450) | patches/code_rankname.tsv | * | shipped
e02 | 対局結果 (match result panel): the two name rows | engine code patch | - | 進藤ヒカル / コナミ - every JP name fits its 12-byte slot | 14-char Latin names on both rows (Shindou Hikaru, Waya Yoshitaka) | - | winner name = panel field 0x02020780+0x18 (16 B), loser = +0x28 (16 B); printed by %14s at 0x08017114 (minimum width, no maximum) | patches/code_namechain.tsv | * | shipped
e04 | campaign story / dialogue bubble (①② name tokens) | engine code patch | sjis | コナミくん (①=name ②=honorific pool - CJK pairs, so JP was never broken) | コナミ kun - the pool suffix packed as one CJK-shaped cell (the Ξ tile) | - | story bubble body x18-227; the ② run measured x=90..120 at f4950 (layout buffer 0x0202FA78) | patches/code_honorific.tsv | * | shipped

## open (3)

ID | SCREEN | KIND | ENCODING | JP | EN | PALETTE | BOX | STAGE | RANGES | STATUS
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
t01 | script conversations | script | sjis | - | - | - | - | - | 0x6B1440+0x60,0x6B37F0+0x60,0x6D7B28+0x70 | open
g02 | title screen: ヒカルの碁 2 logo, GO! burst, PUSH START BUTTON, both copyright lines | painted | - | - | - | - | - | - | 0xEE8AD8+0xA80,0xEE96E4+0xA80,0xEEB0F4+0x1940,0xEECF04+0x1680,0xEEEA54+0x2800,0xEF17C4+0x100,0xEF4D20+0x3180,0xEF8280+0x5E80,0xEFEAC8+0x2340 | open
g03 | pre-title rules/copyright page (Japanese block on white) | script | - | - | - | - | - | - | 0x002050+0x1 | open

## nothing (1)

ID | SCREEN | KIND | ENCODING | JP | EN | PALETTE | BOX | STAGE | RANGES | STATUS
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
t03 | bank C strings | script | sjis | - | - | - | - | - | 0xF00000+0x71140,0xF72810+0x41BF0 | nothing

