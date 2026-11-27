## Pass 62 - ruling 19 keeps the legal blocks Japanese and the new tools get their pins (2026-11-27)

## Rulings

- **Ruling 19** (user, shown both screens): the pre-title splash (g03) and the title card's
  copyright lines (g02) **stay Japanese as shipped** - supersedes ruling 17 (romanize).
  g02's only text element that ever needed work, PUSH START BUTTON, is Latin in the shipped art;
  the logo stays JP under ruling 8. Both index rows moved `open -> nothing`;
  `docs/text-index.md` regenerated. With that, every attributed graphics target is
  painted/shipped/nothing - no `open` gfx row remains.

## Pins added (the standards pass)

- `tools/shared/tools/tests/test_hgscan.py`: montage stays `L` without `--pal`, becomes `RGB`
  recoloured with it (pass-61 render path, previously unpinned).
- `tests/test_mgba_state.py` (both repos): boot to f600 -> `--save-state`; boot -> warp -> 1 frame.
  The resumed frame's WRAM is **byte-identical** to a cold f601 run - game 2: 402,271 B, game 1:
  same verdict. A state round-trip that lost timers or DMA latches would diff.

## What is left in the project (the plan, in order)

1. **In-match rules-panel family** (the one parked graphics cluster): the panel value rows
   `0x834B08/0x834E88/0x835048/0x835208/0x8353C8/0x838068/0x83C728/0x83C8E8/0x83CD68` are
   engine-composited 16x8/8x16 OAM PIECES (pass 60, `work/gfx/p60/o2600.bin`) - row-major canvas
   repaint shreds, so the fix is a piece-geometry pass in `gfx_hg05plate`. The 4th tab-strip copy
   (pair `0xCA99B4` item 17, `tools/gfx_hg05plate.py:143`) lives on that same panel. Survey
   note from this pass: in-match OPTIONS (menu f6300 -> down x4 -> A, poke
   `800:0x0202A9A8:6`) closes the menu back to the live goban and opens no panel - the panel's
   opener is still unidentified (not OPTIONS, not R/score box).
2. **Campaign label pools** `0x99C2E0` (199 blocks) / `0x98DE78` / `0x993A78`: HG04 atlases with
   JP and no stage (pass-60 count of 24). Their colours are NOT in BG pal bank 0 - a
   `hgscan --pal work/p62/pal2200.bin` render is illegible mush (verified this pass). Use the
   pass-59 method: pair the composed plate with a live campaign-screen shot to learn the bank,
   then the `gfx_hg04plate` SPEC chain.
3. **4bpp adjudication**: the whole-dump re-render of `work/hgscan` with the fixed HG05 base +
   chunky plane (package `a4ff287`) and burned-in offsets - 1,455 records pass 60 could not read
   by eye. Mechanical once a per-record palette story exists (candidate improvement: `hgscan
   --pal-bank N`, or feed per-record palettes from the pairing tables).
4. **Text = the translation queue, not extraction**: t01 (101 tables) + the 5,557 `inline` rows
   in `text/` await English; `tools/textins.py` repoints slots mechanically once copy exists.
   This is translator-agent work (batch + reviewer brief: `docs/reviewer-brief.md`).
5. Small debts: `smoke.py`'s first-flag-is-the-ROM-path bug owed to game 1; the `Sumikoro Shini`
   14-char display form for row `0x6873EC` in `text/EN/slots.tsv`; the freeplay-list 13-byte save
   field stays clipped (save-format change, deliberately unpatched).

## Gates
hikaru2 211 passed / 12 skipped (the new state test included); game 1 166 passed / 6 skipped.
Shared package gained the hgscan montage pin.
