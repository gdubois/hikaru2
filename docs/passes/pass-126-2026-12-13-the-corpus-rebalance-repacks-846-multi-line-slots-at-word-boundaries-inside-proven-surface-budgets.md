## Pass 126 (2026-12-13): the corpus rebalance repacks 846 multi-line slots at word boundaries inside proven surface budgets

## What happened
Playtest rounds on v0.7 kept reporting the same class of defect: lines that break where the
Japanese broke them, not where the English needs them (the classroom dialogue, the tutorial
bubbles), plus residual overflow in the tight surfaces. Pass 122 flattened the one-line-able
strings and capped the story bubbles; what was left was the 2+ line corpus still broken at
JP line ends. This pass repacks all of it with one tool, `tools/rebalance.py`, under
per-surface budgets that were measured on screen - never from the JP line count (user
ruling: the flow of the resulting English is what matters, and it must not overflow).

## The rebalance rules (single-sourced in tools/rebalance.py)
- Proven-budget surfaces (`enwidth.INLINE_SURFACES`: story bubbles 30 cols, lesson bubbles 22,
  label/title boxes 10) repack to that budget and MAY collapse lines (greedy word wrap
  minimises line count).
- The problem region keeps its line count - a slot there renders either in the 22-cell bubble
  or the 19-cell narration popup, scene-decided, so merging lines could trade one clip for
  another - and only re-wraps within it.
- Low-band measured fields (`LOW_FIELDS`, fragments of an aligned rendered field) keep their
  line count and repack within the field width.
- The inline band outside a measured sub-range caps at the string's PROVEN native width:
  max(JP line cols, EN line cols) - both render natively today, so the surface is at least
  that wide and a repacked line no wider than it cannot overflow. enwidth's permissive 30 is
  an audit threshold, not a proof; 22 is only the lesson-bubble measurement.
- Everything else (rank-record / saved-card / mid-band stream slots outside the inline band)
  has NO proven budget: left alone, reported only. A cap invented from the string's own
  widest line proves nothing, so repacking there is churn, not flow.
- Wrapping is greedy max-fill at word boundaries with minimum line count and a one-column
  orphan pull-down. Author line ends and JP line ends carry no weight.

## Numbers
- 846 multi-line slots repacked in `text/EN/slots.tsv` (846 insertions / 846 deletions, 7384
  rows, grammar unchanged); 4 slots blocked by a record cap left as-is and reported.
- Overlay pin moved: `tests/test_slots.py` sha256 `6a742586...1bf1d1` (was `866eb285...` at
  pass 122 cont.).
- Battery: 24 of 26 rows DIFF vs the old baseline = the reflow footprint (boot and title
  SAME). Visual adjudication of the dense pairs - campaign_tutorial, campaign_quiz, menu,
  campaign_story, rankrec, freeplay_menu, options, name_entry - shows English's own line
  counts, no clipped or invisible text; the rankrec right panel is complete (PROBLEM 0 %
  sits above the footer); the empty name pill on EN is ruling 24 (the JP default コナミ is a
  trademark), not a regression. Baselines re-pinned after the review: 26 pixel rows and the
  kana gate at 46 shots - kanahunt also scans `build/*.ss0` quick-saves, and the user's
  `line feed 4.ss0` (created 20:01) arrived after the 17:36 pin, so its zero-kana row was a
  new line, not a drift.
- Smoke ok (final frame has content). Gates: pytest green, enwidth audit 0 violations.

## Cleanup in the same commit
- The five pass-122-era one-off fixers (`apply_overflow_fixes.py`, `fix_campaign_dialogue.py`,
  `fix_excessive_line_breaks.py`, `fix_overflow_violations.py`, `fix_unnecessary_breaks.py`)
  moved from the repo root to `tools/oneoff/` with their repo-root paths repaired (kept per
  the keep-probes ruling; their output is already in slots.tsv).
- Probe screenshots `w_*png` moved to `work/qa/probe/` (gitignored scratch).

## Proof frames
- `work/qa/shots/*_pair.png` for the eight adjudicated screens (JP left, EN right, x3).
- `work/qa/battery126.log` (drift run) and `work/qa/battery126_update.log` (re-pin run).

## What this pass is NOT
- Not a width-model change: enwidth stays the audit; rebalance.py consumes its budgets.
- Not a graphics pass: no stage TSV moved; every drawn change is string bytes in the overlay.
