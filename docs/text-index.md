# Text index

Every piece of text in the patch in one place. Source of truth: `docs/text-index.tsv`, cross-checked against the shipped patch stages by `tools/textindex.py` (run from `tools/check.py`'s pytest suite).
`RANGES` are ROM offsets in the post-text image; `*` means the whole write-set of `STAGE`. Notes are in the TSV only (`tools/textindex.py --dump ID`).

## painted (5)

ID | SCREEN | KIND | ENCODING | JP | EN | PALETTE | BOX | STAGE | RANGES | STATUS
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
g04 | in-match SELECT menu: the ten command bars | OBJ tile art | HG02 0xB736CC + HG05 0xB7376C label pair | 終局確認 投了 パス 中断 オプション 待った 検討 ヒント 地合分析 サポート | END GAME / RESIGN / PASS / PAUSE / OPTIONS / UNDO / REVIEW / HINT / SCORE / SUPPORT | modal ink index kept - label tiles are byte-identical in both highlight states (the pill behind recolours) | 18 OBJ sprites for 10 bars | patches/gfx_matchbars.tsv | 0xB7380C+0xD60 | painted
g05 | main menu: the four mode bars (also the management submenu's title bar) | OBJ tile art | HG02+HG05 label pairs 0xF71B30 / 0xF717E0 / 0xF71490 / 0xF71140 | キャンペーンモード フリー対局モード サーバイバルモード マネージメントモード | CAMPAIGN / FREE GAME / SURVIVAL / MANAGEMENT | modal ink index kept - the 12 label tiles are byte-identical in both highlight states (f2100 == the f1100 warp frame with the highlight moved; only the pill recolours) | 96 px per bar (3 x 32x16 OBJ) | patches/gfx_menu_bars.tsv | * | painted
g06 | mode entry: the NEW GAME / LOAD / LINK GAME bars | OBJ tile art | HG02+HG05 label pairs 0x8692D0 / 0x869560 / 0x8697F0 | ニューゲーム ロード 通信対局 | NEW GAME / LOAD / LINK GAME | modal ink index kept - the label tiles are byte-identical in both highlight states (the pill behind recolours) | 72 px per bar (2 x 32x16 + 1 x 8x16 OBJ) | patches/gfx_entry_bars.tsv | * | painted
g07 | management submenu: the four submenu bars | OBJ tile art | HG02+HG05 label pairs 0xF72300 / 0xF71E80 / 0xF720C0 / 0xF725D0 | 碁石コレクション 成績管理 棋譜管理 オプション | COLLECTION / RECORDS / GAMES / OPTIONS | modal ink index kept - the label tiles are byte-identical in both highlight states (f2100 == f2400 with the highlight on 成績管理) | 80 px (碁石コレクション) + 3 x 64 px | patches/gfx_mgmt_bars.tsv | * | painted
g08 | options screen: the three option bars | OBJ tile art | HG02+HG05 label pairs 0xEE219C / 0xEE235C / 0xEE26AC | 名前変更 バックアップ初期化 キー配置 | RENAME / ERASE DATA / KEY SETUP | modal ink index kept - the label tiles are byte-identical in both highlight states (the pill behind recolours) | 48 / 96 / 56 px | patches/gfx_options_bars.tsv | * | painted

## shipped (3)

ID | SCREEN | KIND | ENCODING | JP | EN | PALETTE | BOX | STAGE | RANGES | STATUS
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
t02 | script bank B - record-embedded pointers | script | sjis | - | - | - | - | - | 0x700000+0xD0000 | shipped
t04 | pointers outside the 101 tables | script | sjis | - | - | - | - | - | 0x00D3CC+0x4,0x081600+0x3E9 | shipped
e01 | 成績管理 (rank records): the four VS rows | engine code patch | - | 5-kanji names (進藤ヒカル, 伊角慎一郎) | 14-char Latin names (Shindou Hikaru, Waya Yoshitaka, Sumikoro Shini, Fukui Yuta) | - | name ink x=48..119, row portrait object frame at x=120 (measured off f2450) | patches/code_rankname.tsv | * | shipped

## open (4)

ID | SCREEN | KIND | ENCODING | JP | EN | PALETTE | BOX | STAGE | RANGES | STATUS
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
t01 | script conversations | script | sjis | - | - | - | - | - | 0x6B1440+0x60,0x6B37F0+0x60,0x6D7B28+0x70 | open
g01 | name entry: male/female toggle, portrait frame, name box, keyboard panel, the kana/katakana/latin buttons, OK bar | painted | - | - | - | HG03 0xF441B4 (live), 0xF44164 | 240x160 | - | 0xF447D0+0xB910 | open
g02 | title screen: ヒカルの碁 2 logo, GO! burst, PUSH START BUTTON, both copyright lines | painted | - | - | - | - | - | - | 0xEE124C+0xF50,0xEE8AD8+0xA80,0xEE96E4+0xA80,0xEEB0F4+0x1940,0xEECF04+0x1680,0xEEEA54+0x2800,0xEF17C4+0x100,0xEF4D20+0x3180,0xEF8280+0x5E80,0xEFEAC8+0x2340 | open
g03 | pre-title rules/copyright page (Japanese block on white) | script | - | - | - | - | - | - | 0x002050+0x1 | open

## nothing (1)

ID | SCREEN | KIND | ENCODING | JP | EN | PALETTE | BOX | STAGE | RANGES | STATUS
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
t03 | bank C strings | script | sjis | - | - | - | - | - | 0xF00000+0x71140,0xF72810+0x41BF0 | nothing

