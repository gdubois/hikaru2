## Pass 71 (2026-11-28): the story's speaker cards ship - 12 place cards blind, a live frame is unknowable

### Scope
The pass-70 Next item: sweep every campaign scene-transition card for lettering
(`SceneCardSweep` subagent), then the coordinator ships what the sweep pins.

### The family (work/gfx/sweep/CARDS.md)
16 standalone HG02+HG05 OBJ pairs in one bank (`0x98ECF8`-`0x992E48`), all streaming into
the same strip slots `0x380-0x3BF` (OBJ VRAM `0x17000`); the only other `ft=0x380` record
(`0xB6C6B4`) is one 8x16 glyph, not a card. 2 ship live (pass 58: HIKARU S ROOM, HAZE JH -
SCIENCE ROOM). The sweep poked all 25 story streams one at a time (`0x0202CBB8/CBD8` =
`0x08702B44`..`0x08754EC0`, live line read from `0x0202FA78`): every one renders inside the
science room - the cursor warp never crosses a scene boundary. Poking the script's
scene-change word (`0x20000000`, 15 sites `0x704E80`-`0x71B2A8`) fires the change but
half-loads it (board backdrop, garbled BG, strip EMPTY) - re-proven on the current build at
f5050-poke/f6100 (work/gfx/sweep/probe_long/). So the 14 JP cards are pinned by carrier
identity + a 114-snapshot objfind sweep, with no reachable live frame.

### Shipped (build `dc72c4de…`, 27 stages)
12 single-line cards stage as `patches/gfx_campaign_cards.tsv` (SPEC+INK 15 rows in
`gfx_hg05plate`): KI-IN 1F LOBBY / 5F PRESS ROOM / 6F TENGEN ROOM / 6F HALL / SUMIKORO
ROOM / MORISHITA / OCHI HOME / GO PARLOR / BURGER SHOP / SKATING RINK / GO FESTIVAL /
DOWNTOWN (catalogue row g23). Words grounded in shipped schedule rows + glossary (new rows
スケート場, 繁華街); MORISHITA loses "HOME" (48 px canvas). Held: the two-line composites
`0x990138` (KI-IN GO CENTER + GAME ROOM / EXAM ROOM) - mixed-height band alignment is
derived, not proven, and `GAME ROOM` is the family's tightest fit; ship when a live frame
exists (user playtest crosses it - then `objmap --runs` at the transition pins the frame).

### Proof without a screen
- ROM-level decode: `tools/gfx_cardview.py` (new - screen-order card strip, the fix for
  gfx_pairview printing HG02 multi-cell words mirrored; promoted from the sweep probe) -
  JP over EN comparison `work/gfx/p71/cards_cmp.png`, all legible, W correct.
- Regression: build f3100 shot is 0 px vs the sweep's pre-stage shot - the two live cards
  (byte-identical payloads) carry the strip family's live calibration; battery 22/22; smoke
  ok.
- Pins: `tests/test_gfx_campaign_cards.py` - writes confined to the twelve pairs' payload
  spans, shipped stage == tool regeneration (the fitter raises if a word misses its canvas),
  INK 15 declared.

### Honesty line
Twelve cards ship unseen: geometry and ink are calibrated by the two live siblings, but if
any card streams differently in its scene (a palette nuance, a strip-order difference), only
the playtest sees it. The battery cannot gate these bytes - they never load on a cold route.
`g23`'s notes carry the caveat.
