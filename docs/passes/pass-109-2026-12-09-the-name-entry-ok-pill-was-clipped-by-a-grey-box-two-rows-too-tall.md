## Pass 109 (2026-12-09): The name-entry OK pill was clipped by a grey box two rows too tall

## Report

Playtest round 4 - user, verbatim:

> "The 'OK' pill on name entry doesn't fully render unless selected. I think you're hiding the
> unused pills behind a grey box that's slightly too big."

The diagnosis was exact. The mode-pill grey box was two rows too tall.

## Root cause

The English name entry blanks the three unused mode capsules (HIRA / KATA / A-Z - the English build
runs a Latin keyboard, ruling 23) with a panel-grey box. That box is the `REMOVE` rect in
`tools/gfx_nameblob.py`, applied through build stage `patches/gfx_nameentry_pills.tsv`:

```
REMOVE = [(116, 112, 226, 128, 5)]   # (x0, y0, x1, y1, fill); x1/y1 EXCLUSIVE
```

The capsule row sits at screen x116-225, **y112-125** (110 x 14). But `y1 = 128` is exclusive, so the
box painted y112-**127** - two rows past the capsule row, landing on the OK button's top outline
(screen **y126-127**, base-ROM mode-2 blob art) and painting it panel grey 5. The OK button's top
edge was clipped in every frame.

That is exactly the reported symptom: at rest the overpainted top reads as grey, so the un-selected
OK pill draws without its top edge; when the button is selected the engine's selection highlight
redraws it, which is the "fully rendered unless selected" the user saw. With the overpaint gone the
button renders whole in every state.

## Fix

One value: `REMOVE` y1 `128 -> 126` (`tools/gfx_nameblob.py`). The box now stops at the capsule
row's true bottom. Regenerating the stage drops the 208 rows that painted y126-127 grey (moved
bytes **1527 -> 1319**; the band is now x116-225, y112-125). No code patch - the kana-off walk patch
(`patches/code_kanaoff.tsv`) and the SPEC label blanks are untouched.

## Superseded hypothesis

The In-progress note from the investigation chased an OBJ theory (the OK element as OBJ pair
`0x823670`). The clip is plain mode-2 blob overpaint - the OK top outline is blob art at y126-127 -
and no OBJ change was needed. The OBJ investigation is closed by this pass.

## Proof

- **Regression guard** (`tests/test_gfx_nameblob.py::test_all_three_capsules_draw_nothing`): the OK
  top (x116-225, y126-127) must stay byte-identical to the base ROM. The old `y1 = 128` fails this;
  the new `y1 = 126` passes. The capsule-band check (y112-125 reads panel grey 5, fully attributed)
  is unchanged. Targeted gfx tests: **8 passed** (`test_gfx_nameblob.py` + `test_gfx_namepill3.py`).
- **Battery re-pin** (`tools/qa_baseline.tsv`): `name_entry` 5334 -> 5126 and `name_entry_female`
  5336 -> 5128 - a 208 px drop, exactly the dropped stage rows (each was a y126-127 grey byte in EN
  but the base outline in JP). The other 24 of the 26 baseline rows are unchanged; the battery's kana
  gate ran green ahead of the pixel gate.
- **Visual**: `docs/review/name-entry/ok-top-clip-fix-6x.png` - 6x diff strip, flat grey band before
  the fix vs the dark top outline with rounded-corner bevels after.

## Docs

`docs/re/name-entry.md` and `docs/re/engine-patches.md` corrected to the new REMOVE rect (y1 = 126)
and the y112-125 band. `docs/review/name-entry/` carries the investigation captures (JP / EN bottom
halves, OK+pills zoom, wide bottom strip, and the 6x fix diff).

## Status

Full gate run from the committed tree before commit. Build `db22f86a...` (16,777,216 B).
**Not published** - pre-release audit (jptwin, the 7 live `copy` rows, enwidth/textex coverage) and
the v0.5 release artifacts are still pending.