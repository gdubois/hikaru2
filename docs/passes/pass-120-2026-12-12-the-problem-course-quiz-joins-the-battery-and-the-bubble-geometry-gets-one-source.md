## Pass 120 (2026-12-12): the problem-course quiz joins the battery, and the bubble geometry gets one source

The user's overflow report included the problem-course quiz line ("Where may Black not
play (an illegal point): A, B or C?" - 0x783220) whose tail was invisible because it
rendered past the bubble. Pass 118 reflowed the string, but no battery row ever
screened that scene: the campaign tour stopped at the lesson bubbles (f4000), so the
quiz was proven only by the user's screenshots. This pass puts the quiz on screen in
the battery and gives the problem bubble's geometry a single source of truth.

## The quiz line

- **Probe first** (`work/qa/quizprobe/`, r39): 39 'a' presses at 150-frame spacing walk
  lesson 1-1's content into the A-C question; the question is fully revealed by ~f31600
  and stable through f33400 (shots f031400-f033400). The press list is exactly the
  campaign_tutorial body the tour already runs, plus the 39 presses - so the route
  extension is the probe route's tail, byte-identical.
- **`tools/routes/campaign_tutorial.txt`**: the 39-press quiz window appended (78 lines,
  `2 a` / `148 -` pairs), frame map extended (f25604-f31454), and the pass-14 NOTE
  replaced: these streams ARE in the extracted corpus now (record + inline passes), and
  the EN build renders the story bubble, lesson commentary, lesson label box and the
  quiz in English (on-screen probe 2026-12-12). The parlour choice lists and analysis
  tables remain off this stretch.
- **`tools/qa_tour.py`**: new row `campaign_quiz` (same route, shot f32000, inside the
  idle window). The mid-route `campaign_tutorial` row (f4000) is untouched - the
  appended tail is past its last shot.
- **Edit catch**: the first append carried 4 extra press pairs (43 instead of 39); at
  f32000 the shot showed the NEXT commentary bubble ("A is still open here,") because
  the extra presses had already answered the question. `diff` against the probe route
  caught it; the file is now byte-identical to `work/qa/quizprobe/route39.txt` in its
  body, and the single-line proof shows the full EN question inside the bubble.

## One source for the bubble geometry

The problem bubble's 22-cell wrap / 3-line height existed as literals in three places
(`enwidth.py`'s INLINE_SURFACES row, `enwidth.py`'s PROBLEM_LO/HI, `rewrap.py`'s
BUDGET/MAXLINES/LO/HI). A geometry change now touches one block:

- **`tools/enwidth.py`**: `PROBLEM_LO/HI` moved above INLINE_SURFACES and joined by
  `PROBLEM_WRAP = 22` / `PROBLEM_LINES = 3`; the problem-row of the table uses the
  names. The comment block above the row (pass 20's disproved 26/4 budget, the
  user's 2026-12-08 screenshots) moved up with the constants.
- **`tools/rewrap.py`**: `BUDGET = E.PROBLEM_WRAP`, `MAXLINES = E.PROBLEM_LINES`,
  `LO, HI = E.PROBLEM_LO, E.PROBLEM_HI` - enwidth is the source, rewrap the consumer.
  Docstring fix: the player-name token is 8 columns (`NAME_TOKEN_COLS = 8`), not 12.

## Verification

- `py_compile` on enwidth/rewrap/qa_tour; `tests/test_enwidth.py` +
  `tests/test_rewrap.py` 17/17 green with the constants derived (the corpus fit gate
  re-run against E.PROBLEM_WRAP/E.PROBLEM_LINES classifies all 754 problem-region
  slots ok, unchanged).
- Single-line proof: `qa_shots.py campaign_quiz` shot shows the full EN question
  ("Where may Black not play (an illegal point): A, B or C?") inside the 3-line
  bubble - the string the user reported as overflowing.
- Full battery `--update-baseline` over the 26-row tour green (182 s): 26/26 rows
  shot, kana 44/44 pinned with no mismatches, `qa_baseline.tsv` rewritten with
  `campaign_quiz` as the only NEW row (DIFF 8358 px = the JP quiz vs the EN quiz) and
  zero BASELINE -> RUN drift on the 25 existing rows.