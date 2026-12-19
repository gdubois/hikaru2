## Pass 184 (2026-12-19): the 0x6DEBBC reachability verdict - the reachable quiz draws the B family and the match draws start-banter while the problem-course tutor feedback stays beyond the frontier

## What happened
The OPEN bug from pass 159/161 (the problem-course feedback pair's second family,
`0x6DEBBC` "Correct." / `0x6DEBC8` "Incorrect.", stream `0x6DEAA0`) was the only open
rendering question. This pass walked the two reachable feedback/match contexts on the
current build, vision-read their frames, attributed the family, and closed the bug under
the "VRAM is not a test" attribution clause. No ROM/text/stage change; docs + probe shots only.

## Reachable contexts walked this pass
1. **Campaign tutorial lesson/quiz** (route `tools/routes/campaign_tutorial.txt`, shots
   `work/qa/banter_tut/`). f17800/f18200: lesson 1-1 "What is Go" board + purple commentary
   "For now, try to answer that question."; f20200/f21200/f22240: lesson 1-2 commentary
   ("No stone may be played on a line or inside a square."); f26000/f31500: the A-C
   illegal-point question ("Where may Black not play (an illegal point): A, B or C?").
   That question's feedback pair is proven on-screen (`tools/routes/quiz_feedback.txt`, f33692
   both sides) to be `0x6DF5CC` "Correct." / `0x6DF60C` "Wrong." - the B family, wrong side
   pinned by unique string "Wrong.". So the lesson/quiz feedback is B, NOT A.
2. **Freeplay match** (shots `work/qa/banter/`, carried from the banter slice). f1900: FREE
   GAME / CHARACTER SELECT; f5000: match-start engine dialogue "All right! Win again to..."
   in the yellow bottom box - start-banter, not the A family.
3. **Main menu** (`work/qa/banter_menu/` f1060): CAMPAIGN / FREE GAME / SURVIVAL / MANAGEMENT -
   no top-level problem-course/tutor mode; the tutor lives inside campaign lesson/story scenes.

## Attribution
pass 27 pins stream `0x6DEAA0` as the problem-course tutor's lines (spoken in a story bubble,
26 cells/line, 4 rows max); pass 158 shows slot `0x6DEBBC` -> 正解です。 at `0x6DE960`. So the
A family is the problem-course tutor's correct/incorrect feedback pair. That tutor-feedback
scene is not reached by any current route: campaign natural progression stops at the tutorial
board (pass 14/34), the story-printer cursor warp renders story lines in the science-room
context (not the tutor feedback), and the league/qualifier games would need HINT-driven play
(the frontier pass 34 left open). The reachable feedback/match contexts provably draw the B
family or start-banter, never A.

## Disposition
Closed under the attribution clause: the `0x6DEBBC`/`0x6DEBC8` repoint's drawing context is
attributed to the problem-course tutor feedback, which no current route reaches; the reachable
contexts draw B/start-banter. Mitigation stands (pass 161): both A strings are corpus members
behind the pass-119 rewrap width gate, and A's JP is a byte-duplicate of B's proven strings, so
if a future context draws them they fit. Next lever if ever reopened: HINT-driven league play,
vision-read the wrong side - "Incorrect." vs "Wrong." is the discriminator.

## Checks
- Probe shots: `work/qa/banter_tut/`, `work/qa/banter/`, `work/qa/banter_menu/` (untracked scratch).
- No build; no battery; no test change (docs-only pass).