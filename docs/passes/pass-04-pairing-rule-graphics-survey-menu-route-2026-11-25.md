## Pass 04 - pairing rule, graphics survey, menu route (2026-11-25)

**The record-pairing question (open since pass 01) is closed.** `tools/hgptrscan.py` (new) scans every aligned
u32 for bus/flag/raw pointers landing on an `HG<1..6>` header: 4758 headers, 120 slots, **no run >= 3 slots** -
game 2 has **no table analogue of game 1's `0x2CF250`**. Pairing is adjacency plus a field in the header
itself, pinned by `tests/test_hgbank.py` (5 cases on the shipped dump): an HG01 map is followed by its HG04
atlas, and **HG04 `flags` is the byte offset of the record in the loaded tile pool**, so atlas-local tile =
`entry & 0x3FF - flags//(32 if bpp==4 else 64)`; 4bpp blocks are 64 B = two chunky 8x8 tiles, 8bpp blocks one
64 B tile. `tools/hgbank.py ROM --scan LO HI --pal DUMP --out DIR` composes every map in a range; it decoded
every title/attract/menu record first try.

**Graphics-text survey (Phase 1's last open item) done** for the reachable screens - table in
`docs/re/graphics.md`: menu item bars (`成績管理` etc, 4bpp at `EDC908`+), `オプションモード` bar (`EE124C`),
SCORE panels (bilingual already, `EDD490`/`EDDB88`), ©-credits screen with the JP line
`ほったゆみ・HMC・小畑健・ノエル / 集英社・テレビ東京・電通・スタジオぴえろ` (`EEEA54`), attract logo + manga art,
name-entry panel bank (`F441E4`+`F447D0`). The brush `ヒカルの碁` logo stays Japanese (ruling 11).
lzmatch on the f4400 title VRAM: 63 absent blocks, 0 in the LZ corpus.

**Title card text mechanism proven:** sentinel-painting HG04 `0xEF17C4` (the record the 8-byte `tvhits`
matches pointed at) changed nothing - those matches were incidental. `tools/vram_trace.py` on the OBJ window
shows a DMA conversion routine at `0x08007FC0`-`0x08008194` (32-byte DMA3 copies via a work buffer at
`0x081C0000`) building OBJ tiles from **HG02+HG05 label pairs** (`EF1AC4`+`EF1B14`, `EF2744`+`EF2794`,
`F500E0`+`F50188`): engine-drawn strings incl. `PUSH START BUTTON`. HG05 grammar = **phase-5 engine spike**;
HG04-baked art is directly editable today.

**Phase-2 routes extended:** `tools/routes/menu.txt` (proven cold): title -> name entry, then
**30-frame START press lights OK, A commits** -> engine-text confirm dialog `コナミくん に決定します
よろしいですか？` (Yes/No - the first SJIS-pool dialog seen on-screen), A accepts -> **main menu** by f1600
(`キャンペーンモード / フリー対局モード / サーバイバルモード / マネージメントモード`; pass 05 fixed these
names, first misread here); down*3+A opens the Management submenu (`碁石コレクション / 成績管理 / 棋譜管理 / オプション`).
A plain 2-frame START tap on the name-entry screen does nothing - the long press is required; D-pad
right/left move the name-slot cursor,
up/down the kana grid, A writes the grid char into the name. EWRAM cursor state sits around
`0x0202A9A8`/`0x0202C2CA` (found by ramdiff of step dumps - starting point for the debug tool).

**Concurrent pass 03 landed while this ran:** the `ExtractionPass` subagent moved the 25 game-agnostic tools
into `tools/shared/tools/` (`a43e603`, both repos, gates green) - the probes above ran with
`PYTHONPATH=tools/shared/tools` while the move was mid-flight.
