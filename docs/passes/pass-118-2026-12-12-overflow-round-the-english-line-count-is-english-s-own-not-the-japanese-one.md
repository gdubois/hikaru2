## Pass 118 (2026-12-12): overflow round - the English line count is English's own, not the Japanese one

## What the user reported (playtest round 6)
Three concrete defects plus the systematic complaint:
- "Now it's White's t" - truncated. The narration popup (larger font, ~19-cell text
  area) hard-clips mid-word with no wrap: `0x781054` "Now it is White's turn" is 22
  cells and the printer showed 19.
- "Where may Black not play (an illegal point):" - the text after it overflows and is
  not visible. The problem bubble hard-wraps mid-word at 22 cells and holds 3 lines;
  a 4th line renders past the bubble edge and is lost.
- "The game is over. Which / side is winning?" - the line break lands in the wrong
  place. The author's v marker sat after "Which" (`The game is over. Which` = 23
  cells > 22), so the engine hard-wrapped mid-line and pushed everything down.
- Systematically: "There are still many instances where the text goes to the next line
  when it should NOT. My guess is that you keep the same number of lines in English as
  in Japanese. This is wrong."

## Root cause
The EN strings mirrored the JP v (U+2193) line breaks 1:1. The JP breaks assume
per-glyph breaking inside the box; English words are longer than JP glyphs, and the
boxes differ per surface. Measured geometry (`enwidth.py`, corrected this pass):
- Problem/choice bubble (problem region `0x7808E0..0x7A5843`): hard-wraps mid-word at
  22 half-width cells (no space fallback), at most 3 lines, no pagination - line 4
  renders under the bubble and is lost. Pass 20 had budgeted this stream 26/4 lines
  with no shot proof; the user's screenshots refute both numbers.
- Narration popup (same mode): larger font, ~19-cell text area, hard-clips mid-word,
  no wrap. Which slots land in the popup vs the problem bubble is scene-decided.
- Story bubbles: wrap at 30 cells (pass 103) and the printer paginates them (pass 49),
  so extra story lines page instead of clipping.

## Tools (new + fixed)
- `tools/rewrap.py` (new) - FIXES: re-flows each offending string as ONE stream at
  word boundaries, preferring the author's v ends and sentence ends, filling each
  line. A string that cannot fit the bubble at all is reported for manual rephrasing;
  the tool never guesses a meaning-changing cut. `--report` / `--apply` / `--popup`.
- `tools/textfit.py` (new) - AUDITS the whole corpus: joins the per-stream JP tables
  with the EN overrides by slot address, classifies each stream by its JP ceiling
  (exercise vs story), categories CLIP / MIDWORD / CHOICE? / PAGE+. Exit 1 on
  CLIP/MIDWORD/CHOICE? hits is a review flag by design - "a hit is only a bug on the
  surface that slot actually renders on".
- `tools/enwidth.py` (fixed) - the problem stream was missing from INLINE_SURFACES;
  added `(0x7808E0, 0x7A5843, 22, 3)` plus `PROBLEM_LO/HI` and `NARRATION_CLIP=19`
  for the popup flag.

## Fixes (text/EN/slots.tsv, 581 lines; pin `d2d597ce...`, 7384 rows, grammar unchanged)
- 517 problem-region reflows via `rewrap --apply`.
- 26 hand-written rephrasings (JP-faithful, <=22/seg, <=3 segs) for strings that
  cannot be re-flowed into the bubble.
- Popup-clip shortening: problem-region single-segment strings over 19 cells cut to
  JP-faithful <=19 - e.g. `0x781054` -> "White's turn now" (16 cells).
- `0x7C3384` lesson dialogue re-flowed to 22/3 (its stream ceiling is above 3 lines,
  so the textfit CLIP flag never fired on it).
- 5 CLIP line-count fixes (`0x7A59E0..0x7A5E60`, top/bottom edge cascade) - the
  user's "Where may Black not play" report family.
- The three user-reported strings now read: `0x781054` "White's turn now" (16<=19);
  `0x785200` + 4 siblings "The game is over.↓Which side is winning?↓(no prisoners or
  komi)" (17/21/22 - the v moved after "over."); the illegal-point explanation
  re-wrapped inside 3 lines (e.g. `0x7A90D4` "An illegal play is a↓point you may not
  play↓on;").
- The "text FINAL" constraint's exception clause covers this round: user-ordered
  defect fixes rewrite EN strings in place (not repoints); the test_slots pin moves
  with accepted changes.

## Notes
- `0x7A8FB4` "１－３↓Illegal↓ ↓ ↓ ↓ДPlay" is NOT mojibake: the JP source byte
  `0x8444` is the heart icon (pass 114); cp932 decodes it as U+0414 "Д", and
  `"Д".encode("cp932") == b"\x84\x44"` round-trips - the EN renders "♥Play" mirroring
  JP "♥石を打つ". Do not "fix" the Д.
- 27 slots / 21 unique remain flagged by `rewrap --popup` (single-segment 20-22 cells
  > 19 narration clip): every one's JP original measures 20-30 cells on the same
  surface - the narration popup clips JP identically; as problem text 22 is fine.
  Parity, no regression.

## Verification (all green, build sha1 37c194...)
- pytest gate: 528 pass / 12 skip (includes the test_textfit.py logic tests and the
  test_slots.py pin).
- `rewrap --report`: problem-region slots 754, ok 754; reflow 0, rephrase 0.
- `textfit` sweep: CLIP=0 - no text is lost on any surface. The remaining 329 hits
  (MIDWORD 234, CHOICE? 95; PAGE+ 372 informational) run on textfit's generic
  budgets: most are parity (the JP originals measure >= EN, e.g. `0x7C12CC`
  JP 28 = EN 28 cells), story surfaces paginate, and the hard-wrap surfaces
  break between any glyphs for JP too (no word boundaries exist there). A few
  are NOT parity: `0x6DFE0C` "Now, what will you do?" measures JP 18 < EN 22
  and still fits - the briefing bubble is 26 cells, wider than textfit's
  19-cell choice proxy. The authoritative fit check is `enwidth.py`'s measured
  per-surface audit: 0 over-budget slots corpus-wide (default and `--inline`).
- Battery (`tools/qa_shots.py`): kana 43/43, baseline 25/25 rows match, exit 0 - the
  text changes moved no recorded footprint, no baseline update needed.
- Smoke (Mesen): exit 0, "smoke ok: final frame has content".
- On-screen: the tutorial lesson-bubble deep-shot run plus the three user-reported
  strings re-shot on the built ROM (`work/qa/`, gitignored).