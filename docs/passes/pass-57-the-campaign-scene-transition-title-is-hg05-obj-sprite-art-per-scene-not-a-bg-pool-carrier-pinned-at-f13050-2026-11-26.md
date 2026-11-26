## Pass 57 - the campaign scene transition title is HG05 OBJ sprite art per scene not a BG pool carrier pinned at f13050 (2026-11-26)

### Scope
Resolve pass-56's flagged "card->map identity at f2920/f3000/f13050". Decisive method: read the live
PPU at f13050 (`tools/mgba_run.py --dump oam=... vram=...`) and OAM-decode, instead of BG-map decoding.

### Finding: the bottom black-strip title is OBJ sprites, not a BG layer
At f13050 (`scratch` = shipped EN build) the ヒカルの部屋 signage is drawn by **three OBJ objects**:
`oam17 x138 tile896`, `oam18 x106 tile904`, `oam19 x74 tile912` (all y=128, 8-tile stride, 4bpp, OBJ
palette; ink nibble = **1**, highlight = **15**, 0 = transparent). The three BG layers at f13050 hold only
the room illustration; an exhaustive 16-mapbase x 4-charblock 4bpp brute force never reproduced the shot's
title strip (best diff 313/1152), which is why pass-52..56 (all BG-pool models) missed it.

Carrier located by matching live OBJ VRAM bytes back to ROM: OBJ tile 896/904/912 -> ROM
`0x991218 / 0x991318 / 0x991418`, i.e. one **`HG05`** record at `0x9911f0` (next `HG05` at `0x991540`),
payload tiles begin `~0x991218`. `HG05` is the OBJ-tile record type (not `HG01`/`HG04`).

### Per-scene -> safe to paint in place
`HG05@0x9911f0` spans one title (3 sprites, 0x9911f0..0x991540); there is no `HG04`-style 34-map shared
pool for these titles - each scene-transition card is its own `HG05` 3-sprite block. So unlike pass-55's
BG-pool smear risk, editing this block is local to the one card: no clone/repoint, no freespace, ROM size
unchanged. The f2920/f3000 titles are the same mechanism (different `HG05` blocks) - locate each the same
way (OAM objects at that frame -> OBJ VRAM bytes -> ROM `HG05`).

### Pinning with objmap (coordinator dumps, current-build f13050, campaign_story cold boot)
`tools/objmap.py coord/v13050.bin coord/o13050.bin coord/p13050.bin ROM --box 72:128:96:16`:
`obj#37 box(136,128) 32x16 VRAM0x17000 ROM0x991d78`, `obj#38 box(104,128) ROM0x991e78`,
`obj#39 box(72,128) ROM0x991f78` - all 4bpp, **OBJ palette 2**, prio0; ink nibble 1, outline 15, 0 transparent.
The three 256-byte runs are **unique in ROM** (1 copy each) and live inside one standalone `HG05@0x991d50`
(field3=3 items) - no `HG02` pair (the whole ROM has no `HG02` below 0x991d50), so these scene-card titles are
standalone `HG05` OBJ-payload records, not the `HG02+HG05` menu-bar pairs `gfx_hg05plate.py` drives. Tiles copy
verbatim ROM->VRAM (objmap), so editing the HG05 payload repaints in place: per-scene unique =>
`check_shared_blocks` is trivially clean (the pass-56 clone/repoint is not needed for these titles).

### Paint status (proof-of-reach; EN not landed yet)
Overwriting the three runs zeroes the JP glyph bytes in ROM, but the f13050 shot (campaign_tutorial, and my
campaign_story cold boot) is byte-identical to unpatched: the ヒカルの部屋 copy loaded at the frames I reproduced
is a DIFFERENT branch title (multiple ヒカルの部屋 `HG05`s exist across campaign branches; only the branch that
actually streams responds). The coordinator's coord dumps pin 0x991d78 as the campaign_story-coldヒカルの部屋.
Next step: drive the standalone `HG05` payload through `gfx_hg05plate`'s per-object row-major tile decode +
pal2 modal ink/outline (not a global row-major canvas), and verify on the exact cold-boot campaign_story frame
the dumps came from. f2920 (キャンペーン top-left) and f3000 (葉瀬中 理科室) pin the same way (objmap at those
frames -> `HG05` runs).

Forensics `work/banners/`: `coord/{v,o,p}13050.bin`, `obj_atlas.png`, `hikaru_obj.png`, `cs_bottom.png`,
scratch `objh.gba` (0x991d78/e78/f78 zeroed). No build/ touched; no battery move (nothing shipped).
