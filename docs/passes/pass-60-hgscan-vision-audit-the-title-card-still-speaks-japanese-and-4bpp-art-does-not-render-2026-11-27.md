## Pass 60 - hgscan vision audit: the title card still speaks Japanese, and 4bpp art does not render (2026-11-27)

Date: 2026-11-27. Type: audit pass (read-only - no stage, no tool change, one doc).

### Scope

Everything `tools/shared/tools/hgscan.py` dumped for the current EN build (image sha1
`2d8a8d90…`, `work/hgscan/index.tsv` = 2,910 rows, **1,615 PNG-bearing records**, 8 montage
sheets). For each record: does it carry readable Japanese, and is that JP already overwritten by a
shipped gfx stage? Nothing was painted, patched, or repointed here.

### How it was read

The montage sheets were read at sheet scale, but 2048x3072 sheets render at ~0.5x, which kills an
8-px glyph. So the same pixels were re-cut by hand: the 1,615 PNGs collapse to **434 distinct pixel
contents** (the ROM copies pools constantly), each rendered once with its offset, kind, tile count,
copy count and a PAINTED/unpainted mark stamped above it - `work/hgscan/crops/small_00…10.png` (the
320 records with <=200 tiles, tiles at 2x) and `work/hgscan/crops/big_00…03.png` (the 114 above 200
tiles, 1x), plus zoom crops at 6x-8x (`zoom_title.png`, `zoom_attract.png`, `focus*_00.png`,
`title_credits.png`). Every record in every sheet appears in exactly one of those sheets; the
sheet->record maps are `work/hgscan/crops/sheet_NN.tsv`:

| sheet | records | kinds | offset span |
|---|---|---|---|
| montage_00 | 190 | 93 hg04-4bpp, 97 hg04-8bpp | 0x80E9A0-0xEACB40 |
| montage_01 | 217 | 59 hg04-8, 27 hg04-4, 131 hg05 | 0x8102A8-0xF9A7C8 |
| montage_02 | 239 | hg05 | 0x83A8F8-0x9B2E74 |
| montage_03 | 182 | hg05 | 0xA47744-0xB6832C |
| montage_04 | 254 | hg05 | 0xB6837C-0xC3AF6C |
| montage_05 | 219 | hg05 | 0xC3CC64-0xEC8AD8 |
| montage_06 | 245 | hg05 | 0xEC9120-0xF9C288 |
| montage_07 | 69 | 63 hg05, 3 lz4, 1 lz8, 2 raw | 0x800000-0xFAB220 |

Coverage was computed by arithmetic, not by eye: every payload range each `patches/gfx_*.tsv`
stage writes (472 runs) intersected with each record's payload runs (HG04: `off+16 + cnt*64`;
HG05: the run table's `(HG05 header + 16 + 8*count) + run_off` spans).

**72 of the 1,615 records (4.5%) carry a payload a shipped stage overwrites** - 47 hg05, 24 hg04,
1 lz4; the same arithmetic also lands on 13 HG01 maps, 12 HG03 palettes and 3 `lz-data` rows, which
have no PNG. Per stage: nameentry_pills 259 run hits (the per-capsule blanking writes a lot of tiny
runs), campaign_titles 112, collection_banners/objs 32 each, matchbars 29, freeplay_bars 27,
menu_bars 26, mgmt_bars 19, options_bars 18, freeplay_words 16, title_banners 15, rankrec_panel 10,
options_banner 8, nameentry_gender 6, survival_points 2.

### Finding 1 - the dump cannot show 4bpp art, so 1,455 records are unadjudicable by vision

1,455 of the 1,615 PNGs are 4bpp reads (1,333 hg05 + 120 hg04-`bpp=4` + 2 raw windows). They render
as a one-pixel comb / salt noise, and that is a dump defect, not the ROM's art:

- **HG05 payload base is wrong in hgscan.** `tools/hg05.py:parse` and `tools/gfx_hg05plate.py`
  resolve a run as `(HG05 header + 16 + 8*count) + run_off`; hgscan uses `HG05 header + run_off`,
  so every hg05 PNG reads 16+8*count bytes early and `index.tsv`'s payload spans are wrong by the
  same amount. Proof: pair `0xF71140` -> HG05 header `0xF71168`, count 3, runs at `0xF71190 /
  0xF71290 / 0xF71390`, which is exactly where `gfx_menu_bars.tsv` writes its four 0x600-byte
  blocks; hgscan reads from `0xF71168` onward.
- **The HG04 4bpp plane order is also wrong.** Control: the 8 blocks of `0x8259F4` (payload
  `0x825A04`) are the shipped 240x16 フリー対局 corner tag - pass 59 shipped "FREE GAME" there and
  the battery shot proves it. Decoding those bytes as plane-major 8x8 (`hgscan.tile_gba4`, what the
  dump uses), row-major 8x8, or row-major 8x16 cells yields vertical stripes in all three
  (`work/hgscan/crops/_strip_all.png`) - no letter shape. The blocks hold only 5 distinct byte
  values (`0, 17, 28, 193, 204`), so the data is 4bpp; the nibble/plane ordering is none of the
  three. Same comb for the JP sources `0x99C2E0`, `0xF73628`, `0x81FC80`'s 4bpp neighbours, and for
  all of bank C (`0xF7xxxx`-`0xF9xxxx`, `big_03.png`).
- The two explicit `--raw` windows are mis-binned too: the name-entry blob family is 1 byte/px
  (`docs/text-index.tsv` g01), and the `0xF447D0` title sky atlas renders as a comb at 4bpp.

Consequence: the 157 8bpp reads (156 hg04 + 1 lz8) are legible - pass-23/35's shipped words show up
in them verbatim (`OPTIONS` at `0xEE124C`, `EQUIP` at `0xEC6FD0`, the name-entry keyboard art at
`0x81FC80`) - and everything 4bpp is not. A JP-leftover claim about an hg05 pool therefore rests on
the pass docs and the arithmetic, never on the montage. Fixing hgscan (HG05 base + the 4bpp plane
order) and re-dumping is the prerequisite for a real OBJ-pool audit; it was deliberately not
attempted here (read-only pass, and the correct order needs the game's own loader, not a guess).

### Finding 2 - the shipped title card is Japanese (on-screen proof)

`work/qa/shots/title_en.png` (EN build, f4100/f4600, `tools/qa_tour.py` title row) shows the
logo 「ヒカルの碁 2」 + the 「GO!」 burst and, under the Latin copyright line, the JP credit block:

    © ほったゆめ・HMC・小畑健／エル
    ／集英社・テレビ東京・電通・スタジオぴえろ
    © 2002 KONAMI & Konami Computer Entertainment Japan

(zoom: `work/hgscan/crops/title_credits.png`; the first line's middle token is ambiguous at 6x, the
second line and the 集英社・テレビ東京・電通・スタジオぴえろ chain are unambiguous). g02 is
`status=open`, and its nine HG04 records are all in the dump with **no stage touching them** - this
is the one leftover confirmed with pixels rather than inference.

### The table

Covered-by is a `patches/gfx_*.tsv` stage (shipped) or a text-index row; "LEFTOVER" = JP content,
no stage touches its payload. Kind `b4`/`b8` = the container's declared bpp.

| offset | kind | what it says / what is in it | covered-by / status | screen guess |
|---|---|---|---|---|
| 0xEEEA54 | hg04 b8, 160 tiles | JP text rows: katakana + kanji words, ~12 px tall, indices 17-31 (`zoom_attract.png`) | LEFTOVER (g02 open) | title attract card f4100-f4600 |
| 0xEECF04 | hg04 b8, 90 tiles | proportional-serif text band of the same card - Latin/romaji-shaped glyphs, JP content partly legible | LEFTOVER (g02 open) | title attract card |
| 0xEEB0F4 | hg04 b8, 101 tiles | text band above it (faint; Latin words + JP credit line) | LEFTOVER (g02 open) | title attract card |
| 0xEE8AD8, 0xEE96E4 | hg04 b8, 42 tiles each | logo-band fragments; no letter shape readable at 3x | LEFTOVER as part of g02 | title logo band |
| 0xEF17C4, 0xEF4D20, 0xEF8280, 0xEFEAC8 | hg04 b8, 4-378 tiles | sky/cloud backdrop, no text | none needed | title backdrop |
| 0x81FC80 | hg04 b8, 200 tiles (blob window) | name-entry keyboard art: `A-Z`/`0-9` panel **and** the kana/katakana grids | expected JP - ruling 13 keeps the kana grid as the input method (g01 painted the pills) | name entry |
| 0x815DD0, 0x817F60, 0x81C130 | hg04 b8 | the blob's kana grid / portrait rows (1 byte/px data) | expected JP (g01) | name entry |
| 0x813AF0 | hg04 b8, 122 tiles | pill/panel chrome | stage nameentry_pills (`0x814240+0x780`) | name entry |
| 0xEDB000 | hg05, 84 tiles | the ファイルセレクト title bar (pass 59 measured and parked it: ink runs past the right orb) | LEFTOVER | free-play file-select f7500 |
| 0x829510, 0x829690, 0x8299D8 | hg05, 10-14 tiles | the rules/support tab words (`0x8294F0/0x829670/0x8299B0` pairs) | LEFTOVER (pass 59 STOPPED) | free-play rules f2600 / support f3500 |
| 0x829D50, 0x82ABB0 | hg05, 112 tiles each | the tab strips that bake the same katakana and show through the word art | LEFTOVER (pass 59 STOPPED - strip + words must ship as ONE stage) | same tab row |
| 0x834B28, 0x834CA8, 0x834DA8, 0x834EA8, 0x835068, 0x8374C8, 0x837680, 0x8377B8, 0x83C908, 0x83CA88 | hg05, 6-12 tiles | the panel rows 九路盤 / 十三路盤 / 十九路盤 / 5目半 / ノーマル / なし / 最良 (ROM-unique, some words twice) | LEFTOVER (named in pass 59, not in `gfx_freeplay_words`) | free-play rules/support panels |
| 0x99C2E0 | hg04 b4, 199 blocks | the campaign card glyph pool shared by 34 BG maps (pass 55: in-place paint smears) | LEFTOVER - parked to the `plate_core` clone/repoint route | campaign transition cards |
| 0x98DE78, 0x993A78 | hg04 b4, 57/53 blocks | the campaign strip's own adjacent glyph set (pass 56) | LEFTOVER | campaign strip plates |
| 0xF577D0 | hg04 b8, 79 tiles | shared plate body blocks (g16's "shared 0xF577D0/0x99C2E0 pool") - flat chrome fragments, no glyph shape at 8x | none (no text) | free-play panel body |
| 0x800000, 0xF447D0 | raw b4 windows | mis-binned reads (blob is 1 byte/px; the sky atlas is 8bpp) | not adjudicable | name entry / title |
| 72 records in the stage cross-check above | hg05/hg04/lz4 | the shipped bar/banner/pill/plate families (g01, g04-g17) | covered by their own stage rows | menu, mgmt, options, match SELECT, collection, survival, rankrec, free-play, campaign titles |

Counts: 1,615 records read; 72 covered by a shipped stage; **JP-read confirmed by pixels: 1 screen /
5 records** (the g02 title card family); **JP-by-design: the name-entry kana grids**; **LEFTOVER
candidates with no stage: 24 records** (the 5 g02 text/logo records + the 16 pass-59 tab-word,
tab-strip, panel-row and file-select records + the 3 campaign-pool atlases); **unadjudicable at the
dump's current decode: 1,455 records** (all 4bpp).

### Crops for the coordinator

1. `work/hgscan/crops/title_credits.png` - the shipped title screen's JP credit block (the finding).
2. `work/hgscan/crops/zoom_attract.png` - `0xEEEA54` rows of katakana/kanji inside an unpainted record.
3. `work/hgscan/crops/_strip_all.png` - the shipped "FREE GAME" tag decoded three ways: no letters
   in any of them (the 4bpp decode defect).
4. `work/hgscan/crops/focus_00.png` - `0xEE124C` reading `OPTIONS` and `0xEC6FD0` reading `EQUIP`
   (proof the 8bpp path works, so the 4bpp failure is not a viewing artifact).
5. `work/hgscan/crops/big_03.png` - all of bank C (`0xF7xxxx`-`0xF9xxxx`) as comb noise.

### Not checked

No emulator run of my own - the title claim reads the committed battery shot; the hg05/hg04-4bpp
leftovers are attributed from the pass docs plus the payload-range arithmetic, because the dump
cannot render them. No fix was made to `hgscan.py` (out of scope for a read-only audit); its HG05
base off-by-`16+8*count` and its 4bpp plane order should be corrected and the dump re-run before
any per-pool JP verdict is trusted.
