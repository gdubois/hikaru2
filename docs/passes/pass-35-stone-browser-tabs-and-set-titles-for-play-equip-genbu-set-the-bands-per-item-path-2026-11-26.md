## Pass 35 - stone-browser tabs and set titles: FOR PLAY / EQUIP / GENBU SET, the BANDS-per-item path (2026-11-26)

### Scope
Close pass 33's three collection-screen leftovers - 対局用, 玄武の碁石, 装備中 - with one new
stage (`patches/gfx_collection_objs.tsv`), one new tool path (BANDS-per-item) and one plate
SPEC entry. No text work. Proof ran on a scratch ROM (`work/gfx/g35/scratch_objs_only.gba` =
base + this stage only); the battery, build and BPS stay with the coordinator.

### The rows, pinned (objmap at f5600, route `collection.txt`)
HG02 x/y are group-relative, so pass 33's record reading could not place the sprites; the live
OAM says: 対局用's pair `0xECAEE8` streams word items 32x16 at (164,24) + 16x16 at (196,24)
(ROM payload `0xECB008`), and its 16x8/32x8 **underline-bar items** at (164,40)/(196,40)
(`0xECAF48`) - bar tiles stream from the same pair record and must survive byte-identical.
The 玄武の碁石 pair `0xECC3E8` streams two 32x16 items at (156,64) + (188,64) - one pair per
stone set: `0xECC3E8` 玄武, `0xECC628` 青竜, `0xECC868` 朱雀, `0xECCAA8` 白虎, `0xECCCE8` 麒麟;
all five ship byte-identical copies of the 碁石 half (obj#17 matched one tile run at five ROM
offsets), and only Genbu is drawn on any recorded (empty-SRAM) frame - the other four are
painted from the same spec and ship, unverifiable on screen until saves hold their stones.

### 装備中's carrier: a BG plate, not an OBJ pair (pass 33's open question, settled)
Re-hunt with objmap at f5600/f5650 credited `0xECD640`-`0xECD9E0` - those are the stone-icon
pairs that ride *over* the panel; no pair owns the tab glyphs. The carrier is the panel plate
itself: HG01 map `0xEC6E20` + HG04 atlas `0xEC6FD0` (104x128, 8bpp), found by a stride-0x80
zero-sweep of HG01/HG04 headers over the panel region, then `gfx_hg04plate --map` render
confirms 装備中 painted at plate (135,20). It is *not* runtime-composited.

### Method: BANDS per item
`gfx_hg05plate.BANDS` entries grew from one strip box to per-item boxes:
`word -> [(item, x0, y0, x1, y1[, body, fill, edge])]`, on-screen order, each item's box
carrying that slice of the word (canvas = boxes concatenated). That lets a word span
mixed-height items at its own vertical offset and leaves the pair's other items untouched.
The browser words declare **body 0**: the JP labels are outlined glyphs on transparency, so
the box's modal pixel is the white FILL - the pass-31 pill trap; fill 14 / edge 2 are the JP
ink pair. The underline bar items stay byte-identical (test-asserted).

### Block budget: why EQUIP, not EQUIPPED
The tab's 12 glyph cells own their atlas blocks, but every strip cell from x40 on rides the
body block shared with 70 other cells and the rounded trim owns x0-7 (pass-33 rule) - 32 px
usable, and EQUIPPED measures 47 px at the 1x house caps. The tab therefore reads **EQUIP**,
suffix dropped like the pass-33 banners. Copy table: 対局用 -> FOR PLAY (the play-use tab
opposite the equipped tab; game-1 shipped no such label), 玄武..麒麟 の碁石 -> GENBU / SEIRYU /
SUZAKU / BYAKKO / KIRIN SET (the glossary's romanised set names - the engine list row 6F74C4
already ships these names), 装備中 -> EQUIP. Ink stays plate-native: navy 14 glyphs, body 1
white (an early pass with body 5/yellow was caught by the A/B shot and reverted).

### Stage / tests / battery
`patches/gfx_collection_objs.tsv`, 9 runs (HG05 payload `0xECB008+0x180`, five set windows
`0xECC428`/`0xECC668`/`0xECC8A8`/`0xECCAE8`/`0xECCD28` +0x200 each, plate blocks
`0xEC76A0`/`0xEC79E0`/`0xEC7D20`), wired as the GFX_STAGES entry after `gfx_survival_points`;
text-index row g14. `tests/test_gfx_hg05plate.py`: BANDS split (ink reaches both word items'
outer columns, the bar payload unchanged, the five shipped 碁石 copies agree pre-paint and
each carries EN ink after); hg04plate's shipped-stage test now covers the new plate.
`gfx_stagescan` 0 collisions. Scratch proof `work/gfx/g35` (browser f5600 + effect editor
f5700 - the same plate and pairs back that panel too, so the words read there as well;
objmap run-diff shows only the four word rows changed). Guards: f2400/f3450/f3600 0 px.
Battery expectation: the `collection` f5700 row gains **1,482 px at x[143,216] y[24,76]** =
FOR PLAY 623 px x[164,211] y[24,39] + EQUIP 297 px x[143,174] y[42,53] + GENBU SET 562 px
x[156,216] y[64,76]; no other row moves.
