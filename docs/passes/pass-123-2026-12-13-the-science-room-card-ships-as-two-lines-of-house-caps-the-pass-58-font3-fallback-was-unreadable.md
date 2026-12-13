## Pass 123 (2026-12-13): the science-room card ships as two lines of house caps - the pass-58 FONT3 fallback was unreadable

## What happened
Playtest on the user's savestate `build/science room.ss0` (f3000 transition banner): the
葉瀬中 理科室 place card read "HAZE JH - SCIENCE ROOM" in FONT3 3x6 (87 px) - "too small and
unreadable", and "the reading is not clear". Root cause: the pass-58 one-off
(`patches/gfx_campaign_titles.tsv`, HG02+HG05 label rows) typeset the one-line string with the
house GLYPHS 5x7 caps first; 22 chars = 131 px do not fit the 96 px band (3 items x 32x16),
so `typeset_w` fell back to FONT3's 3x6 - legible only at 4x.

## The fix
The card moves out of the one-off and into `gfx_hg05plate.BANDS` as `0x991D28`, the same
two-line recipe the two Ki-in cards (0x9908B8 / 0x990138) already ship:
- line 1 "HAZE JUNIOR HIGH" rows 0-6, line 2 "SCIENCE ROOM" rows 8-14, each an 8-row box
  centring its 7-row caps; the boxes cover all 16 rows, so no JP ink survives;
- house GLYPHS 5x7, white ink 15 on the shared HG03 plate (0 = OBJ transparency), edge == fill
  (the JP art has no outline) - line 1 is 95 px of the 96 px band, line 2 71 px;
- screen L->R = items 2,1,0 (record order runs right-to-left, the 0x991518 shape);
- full name, no abbreviation: the glossary lists 葉瀬中 = "Haze Junior High" and approves no
  short form (Ki-in is glossary-approved; "JH" is not a name).

Files: `tools/gfx_hg05plate.py` (BANDS entry), `patches/gfx_campaign_titles.tsv` (48 science
rows + the header line out; HIKARU S ROOM stays), `patches/gfx_campaign_cards.tsv`
(regenerated over 15 pairs - diff is additive: two header rows + the 0x991D78 run row, every
existing row byte-identical), `tests/test_gfx_campaign_cards.py` (PAIRS + 0x991D28).

## Evidence
- Build green: 34 gfx stages, old-byte asserts pass, sha1 `2ee6523d2da802b390ca6ed6c90f265515474f6b`.
- `tools/check.py`: 535 passed, 12 skipped (the cards test regenerates the stage from the
  table in PAIRS order and byte-compares - the gate for this move).
- `gfx_cardview` record-space render: two centred lines, no JP residue.
- On-screen (`campaign_tutorial` + the `800:0x0202A9A8:6` warp, f3000): the banner reads
  HAZE JUNIOR HIGH / SCIENCE ROOM at 1x, white on the dark band, centred; JP/EN side-by-side
  in `work/qa/science_card_jpen.png`. The JP kanji span the same 16-row band the two lines now fill.
- Story bubbles in the same scene (f3840, f4000): both lines complete inside the bubble -
  the "Hikaru lef" frame is the typewriter mid-line, not an overflow; enwidth already budgets
  this string (30 hw x 2).
- Battery: all 26 diff rows unchanged (no row shoots the banner frame ~f2950-3200). The kana
  gate flagged `build/science room.ss0` as a NEW shot (the user's savestate landed after the
  last pin write; its count is 0 - the old FONT3 card is Latin, no kana ink - and stable, the
  savestate is a static file). `--update-baseline` pinned it; `qa_baseline.tsv` re-diffed
  byte-identical, `qa_kana.tsv` gained exactly the one row.

## Notes
- The banner is only on screen ~f2950-3200 of the transition; the OBJ stays alive to f12700
  but draws nothing after the fade, which is why no tour row ever pinned it. If a future pass
  wants card coverage, add a row shooting ~f3000.
- Name entry / small glyphs / v0.7 release: unchanged open items (see `docs/status.md`).