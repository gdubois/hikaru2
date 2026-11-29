## pass 93 (2026-11-29) - the scene-card table at 0x7D6A88 is the selector, so the two-line Ki-in card is on screen

### Scope

The standing Next item ("the two-line scene cards `0x990138` need one live Ki-in-transition
frame, then two `gfx_hg05plate` SPEC rows") and pass 71's open question ("a live frame is
unknowable"). Deliverable: one frame where `HG02 0x990138` (日本棋院 囲碁研修センター / 対局場)
is on the bottom OBJ strip, plus the select mechanism written down.

### The selector (`docs/re/cards-990138.md`, new)

The campaign picks the transition card from a **17-row table at ROM `0x7D6A88`, stride `0x18`**:
u16 `HG02` record id at `+0x00`, u16 `HG05` id at `+0x04`, the shared `HG03` strip plate
(`0x03FA` = `0x98ECC8`) at `+0x08`, flags `2` at `+0x14`. **The row index is the campaign scene
index** - row 7 = ヒカルの部屋 (live `f13100`-`f18300`), row 15 = 葉瀬中 理科室 (live
`f3100`-`f12700`), row 5 = `0x990138`. Scene changes (story/scene opcode `0x2001`, handler around
`0x3BFA0`-`0x3C060`, store at `0x3C05C`) write the chosen row into the per-scene array
`0x0202C2BC + 2*scene_id`; the loaded card pointers land at `0x0202CC98`/`0x0202CC9C`/`0x0202CCA0`
and the strip DMA (`0x60017000+0x3800`) fires in the same frame (`f2953` for the prologue chapter
load). The JP ROM's `f4900` map reads `map[0x08]=3, map[0x09]=4, map[0x0A]=5, map[0x0D]=15` - so
**scene `0x0A` is the `0x990138` card**, the third stop of the prologue chapter's own itinerary.
Record ids resolve to the carriers in bank order, verified at `0x03FA` (HG03), `0x0403`, `0x0407`,
`0x0409` -> `HG02 0x991518`, `0x0411`.

Nothing else selects the card, and no route reaches it: the pass-71 story-cursor warp aimed at the
scene command naming index 5 (`0xFA000108` + `5` at `0x702B24`, 83 such sites) never leaves the
science scene; the `0x702A5C` operand word is *not* the prologue selector (patch = no effect);
pokes of the map/pointer words lose to the same-frame table read at `f2953`; A-mashing stops at
the tutorial board `f25140` (pass 14).

### The frame: `tools/force_scene_card.py` (new)

The tiles are written once per scene load *from the ROM table*, so the force is a 4-byte table
edit: point the live scene's row at another row's record pair. `force_scene_card.py ROM --row 15
--card 5 --out SCRATCH.GBA` (any row, JP or EN cart) reproduces the byte-for-byte patch
`0x7D6BF0 0411 -> 0403`, `0x7D6BF4 0412 -> 0404`. On `campaign_tutorial.txt` the science-room
scene then carries the Ki-in card: `f3100`/`f4900` shots (`work/gfx/p91/card_990138_*.png`), and
`objmap --runs` pins the strip to `0x9901b8/2b8/3b8/4b8/6b8/7b8` = `0x990138`'s payload runs.
Screen-bonus: the mixed-height composite is **top-aligned** (four 32x16 + 16x32 + 32x32 items, all
at OAM y = 120 - not the 128 the one-line cards use), which `CARDS.md` had only derived.

### English build: placement proven, lettering still missing

`tools/gfx_scratch.py` replays the shipped pipeline onto `work/gfx/p91/en_scratch.gba`; the table
is **byte-identical** JP vs EN (`0x7D6BF0` = `1104 0000 1204 0000` in both - no shipped stage
repointed a row), so the same force applies. At `f3100` the two-line card sits correctly on the
English strip (plate, OBJ pal2, alignment, nothing clipped) but the art is still **Japanese**:
`0x990138` (and `0x9908B8`) have no `gfx_hg05plate.py` SPEC row - the SPEC comment defers them
until a live frame exists. That frame now exists, on both carts, so the two SPEC rows
(`KI-IN GO CENTER` / `GAME ROOM`, bands per the item list in the doc) are unblocked.

The force also gives pass 71's 12 blind-shipped cards their first on-screen check: rows 3/8/10/11
(`0x98ECF8`, `0x9917E8`, `0x991518`, `0x992078`) render legible, centred, un-clipped
(`KI-IN 1F LOBBY`, `MORISHITA`, `SUMIKORO ROOM`, `BURGER SHOP`,
`work/gfx/p91/en_blind_cards_strip.png`).

### Not shipped

`work/gfx/sweep/CARDS.md` carries the follow-up paragraph and its `0x990138` row now reads
"forced live `f3100`, never on a natural route" - but `work/` is gitignored, so that file stays
scratch; the durable record is this pass entry and `docs/re/cards-990138.md`. No build, no
battery run: nothing shipped touches a cart.
