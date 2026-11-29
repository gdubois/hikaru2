## Pass 76 (2026-11-29): the card board-size numerals are engine text, the interrupt badge is art

## Done
- **The 「九」 on the free-play mode cards is not drawn art.** It is the `%s路盤`
  composer (JP inline slot `0x02E0A8`, already EN `%s`) with `%s` filled from the game's
  kanji-numeral pointer block `0x6875C0-0x6875EC` (stream `687404`; JP strings inline at
  `0x0812E4-0x081314`: `〇 一 二 三 四 五 六 七 八 九 十 百 千`, 4-byte records). So the
  text overlay reaches it: 11 rows shipped (`0x6875C0..0x6875E4` -> `0..9`, `0x6875EC` ->
  `1`, so 十三/十九 compose to `13`/`19`). Registered as row **t05** in
  `docs/text-index.tsv`. The neighbouring full-width-digit block `0x687594-0x6875B8` is
  what *numeric* `%s` values ride (why komi already read `5.5`) - untouched.
- Proof, cold-boot A/B with the same tree so concurrent text work cancels
  (`work/gfx/fileselect/scratch_base.gba` vs `scratch_en.gba`): f7500 **54 px at
  x85-94 y98-107** (exactly the glyph box), f7200 **267 px at x174-210 y149-158** (another
  numeral on that card state), f8100 identical; **0 px** on every campaign control frame
  (`ab_story_base/_en` f4720, `ab_tut_base/_en` f4760/f12040/f14640/f17760). Diffing
  against the then-stale `build/` ROM shows ~2000 px there - that was the other passes'
  text work, not this change: always A/B one tree.
- `tools/gfx_shotfind.py` (exact-colour ink rule) and `tools/gfx_tilefind.py`
  (colour-bijection rule) both return **0** candidates for the nine's box over the whole
  VRAM dump - correct, engine text with an outline composite; the strict rules also reject
  every tile because the neighbouring yellow board icon shares the colour. Kept as probes,
  with that caveat recorded in `tools/README.md`. `tools/gfx_pixeltile.py` (screen box ->
  VRAM tile -> ROM with no PPU config) is the one that pinned the badge.
- Promoted `work/gfx/fileselect/mken.py` -> **`tools/gfx_scratch.py`**: replays build.py's
  pipeline (textins overlay + every stage TSV from `tools/audit.py:gfx_stages`, same drift
  assert) onto a scratch ROM under `work/`, so a live subagent can prove a stage without
  running `build.py` or writing `build/`.

## The red 「中断」 status badge ships as OPEN
`中断` exists in the ROM only 5 times, always inside dialogue strings - no standalone
slot, so textins cannot reach it. Drawn art, and the carrier key is the **HG02 header
`0xEDC5A8`** - `0xEDC5C0` is that record's own HG05 header (tile run `0xEDC5D8`, 256 B =
one 32x16 item). Pass-74's key rule again: a `BANDS` row keys on the HG02 header, not on
the HG05 header sitting next to it. OAM row #2 at f7500 = x24 y65, tile `0x1B0`, VRAM
`0x13600` (`tools/probes/freeplay_quit/f007500_{oam,palette,vramfull}.bin`); the tile
bytes match ROM `0xEDC5D8` verbatim and reproduce the shot's badge ink **190/190 px**.
Faces declared from the decoded tiles, never the modal pixel (the pass-60 lesson): body
**0 = OBJ transparency** (322/512 px of the item are index 0, rows 11-15 empty; this
sprite's OBJ pal 7 is black 1 / grey 2 / red 3 (`246,0,65` raw = the shot's `(247,0,66)`)
/ white 4 - the plate orange is not in that palette), fill **3** (JP red, 69 px), edge
**1** (JP black outline, 99 px - the modal rule would have flipped ink and outline);
JP's 22 px of grey 2 correctly vanish. One `BANDS` row (`tools/gfx_hg05plate.py:157`),
stage `patches/gfx_fileselect_badge.tsv` (one row at `0xEDC5D8`, 256 B, 126 bytes
differ), registered in `build.py`, pinned by `tests/test_gfx_fileselect_badge.py`.
Proof (scratch pair through `tools/gfx_scratch.py`): f7500 **203 px changed, bbox
x24-52 y65-75**, inside the unchanged sprite box x24-55 y65-80; red ink JP 69 px
x25-51 y66-74 -> EN 68 px x28-50 y69-75, no kanji residue. f7200/f8100 and every campaign
A/B frame (story f4720, tutorial f4760/f12040/f14640/f17760) **0 px** - `0xEDB000` /
`0xEDC5xx` do attribute there as shared chrome, the stage just does not move them.
Legibility: the white-hand OBJ crosses the word, but OPEN keeps the JP kanji's red mass
(68 vs 69 px).

## Trap: editing `build.py`'s stage tuple
An agent's one-line edit replaced the whole line and silently dropped
`patches/gfx_rules_values.tsv` from `GFX_STAGES`. `tests/test_stage_shape.py` and
`tests/test_gfx_hg05plate.py` caught it (pair `0x834b08` drift) - never eyeball that
tuple, run those two tests after touching it.

## Copy ruling
The badge is a *status*, not an action: it marks a game interrupted and resumable
(`中断データから再開します` = "resume from the interrupt data"). Glossary row added:
**`OPEN`** (32 px canvas, Go-record idiom). Rejected `QUIT` (reads as an action and
collides with the shipped SELECT-bar tab ruling `中断 -> PA / USE`, same table) and
`ABANDONED`/`SUSPENDED` (no room).

## Trap
`十 -> 1` is a shortcut: right as the tens digit of 十三/十九, wrong for a standalone 十
(10-stone handicap, `十子`). `百`/`千` deliberately stay JP because composite numerals
need the kanji - 二十三 would break under an Arabic map. Whether any reachable composer
renders a standalone 十 is the open question this pass is auditing (`NumeralConsumer`).
