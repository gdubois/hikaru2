## Pass 170 (2026-12-18): the vision inventory loses its stale frame maps, one surface per row, and the gate re-drives red-only-on-bug-2

## What happened
The round-8 re-drive of the unbypassable vision gate found the inventory itself was
lying about four screens: three rows shot frames that no longer show the surface they
ask about on the current build, and the quiz row mixed two surfaces into one row so
every question had to answer on every frame. Fixed the rows against fresh probes,
split the quiz row, re-drove all twelve rows, and session-judged all 17 shots
(the LM Studio backend accepts connections but serves no models, so the documented
session-judge bridge is the path: `record --answers`, provenance `omp-judge`).

## Row-by-row evidence (all probes on the current build ROM)
- `story_dialog_science` was rooted on `tools/routes/campaign_story.txt` f5150/5250/5450.
  f5450 on the current build shoots the NAME COMPOSER (portrait + keyboard pill), not a
  story bubble: that route's frame map is stale. Re-rooted to `campaign_tutorial` with
  the warp poke, frames 4835 and 4900 - both probed settled on the blue bubble
  ("Sorry for weak opponents. / Kimihiro is stuck with exams."), two full lines, no clip.
- `tutorial_bubbles` f17760 is mid-typewriter ("For now, try to answer / tha"); swapped
  for the settled 18100 ("If not, Hikaru and / I explain that topic."), 14640 kept
  (settled, verified).
- `quiz_feedback` mixed surfaces: the question bubble is replaced by the A/B/C choice
  pill at ~f32500 (probed: 31600/32000/32400 bubble-only, 32600/32900/33096 pill-only,
  33692 feedback bubble + red X, 33800 feedback gone). The old row asked "the question
  text AND the answer pill" of frames that show only one. Split into three
  single-surface rows: `quiz_question` 31600/32400, `quiz_choices` 32600/33096,
  `quiz_feedback` 33692. The gate applies each row's questions to each of its frames,
  so a row must be one surface.
- `endgame_dialog` 13050/13500 are mid-typewriter ("Score analys / is") and 14000 is
  the scoreboard - a different surface. One settled frame, 13800 ("Move stones / for an
  easy / count" + speaker pill).
- `freeplay_options_panel` f7900 re-read clean: title, tab strip, all rows English, no
  clip. The old false verdict was a judge misread of the Support/GO!/Rules tab chrome
  (pass 169's JP A/B already ruled it identical layout). Row kept.

## The re-drive and its verdicts
`vision_qa.py drive` 12 rows / 17 shots green on the current build sha. Session judge
read every shot (plus zoomed pill crops for the glyph-count question): 41 verdicts,
38 true, 3 false - all three are bug 2 (name glyphs draw as bar/zigzag marks instead of
body-font glyphs; OPEN since pass 153, forensics pass 166). The gate therefore fails
on exactly those three and nothing else: the unbypassable rule is red while bug 2 is
open, by design.
Name-pill ground truth for the ghost/doubling question came from RAM, not pixels:
`--ramdump` wram at f1220/f1300 gives the count byte at 0x2A9C0 = 3 and 6, and the
buffer at 0x2A9AE holds 3 and 6 identical glyphs; the pill draws 3 and 6 glyph marks
(zoomed crops) with the cursor circle in the next slot. No doubling, no ghosts -
the marks' shape is bug 2, not the counter.

## Tool fix
`vision_qa.py write_results` died sorting the merge when `record` fed int frames over
string-framed file rows (`'< ' not supported between instances of 'int' and 'str'`).
Keys now normalize through `str(frame)`; `gate` already looked up `str(frame)`.
Regression test extended in `tests/test_vision_qa.py` (int frame over str rows, latest
wins). The stale superseded shots were deleted from `work/qa/vision/` and
`results.tsv` rebuilt from the current inventory so the file carries no dead keys.

## State after
Gate red on bug 2 only. Bug 2 forensics continues (Bug2Re on the glyph-source recipe
from pass 166). No ROM/text/stage change this pass.