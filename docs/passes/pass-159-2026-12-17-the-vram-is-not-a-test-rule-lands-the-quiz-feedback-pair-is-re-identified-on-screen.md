## Pass 159 (2026-12-17): the "VRAM is not a test" rule lands; the quiz-feedback pair is re-identified on screen

## What the user ordered
"VRAM is not a test" - byte/VRAM checks never close a rendering bug; proof = cold-boot key
route + per-step emulator frames + LLM vision read of every step shot; save-state warps are
triage lookers only. Implemented as:
- `AGENTS.md` Rulings: the bullet, dated 2026-12-17.
- `docs/coding-standards.md`: new section **"Rendered-text proof"** - the rule, the
  byte/VRAM-is-insertion-evidence clause, the savestate/poked-ROM triage clause, and the
  **reviewer bounce clause** (a rendered-text claim with byte/VRAM-only, savestate-only, or
  step-shot-without-a-vision-read evidence is bounced as Important, never approved).
- `docs/reviewer-brief.md`: the Evidence bullet now cross-references the standard, so the
  bounce clause is actionable at review time.
No ROM, text or stage byte changes this pass.

## The quiz-feedback probes (cold route, boot-to-feedback, vision-read every shot)
Route `tools/routes/quiz_feedback.txt` (checked in): the campaign_tutorial prologue + the
answer window. What the probes established on the current build:
- **Input mapping.** The A-C choice pill takes input only after wake presses: `a` at f32500
  and `b` at f32800 are visible no-ops (shots f32798/f33096 unchanged question + pill);
  `down` at f33100 moves the pill cursor (A->B); `a` at f33400 confirms. A wrong answer is
  the same shape with `down down` (A->C) then `a`.
- **Both feedback strings rendered, read by vision.** Correct side (f33692): magenta bubble
  "Correct." + a red X on the chosen centre point (B = the illegal point). Wrong side
  (f33692 of the down-down variant): "Wrong." + red X on C. The small icon at the bubble's
  bottom-right is the 0x844x icon glyph (pass 114), not mojibake.
- **The pair drawn here is `0x6DF5CC` "Correct." / `0x6DF60C` "Wrong."**, not the 0x6DEAA0
  pair. Elimination: "Wrong." exists nowhere else in the corpus (single slot `0x6DF60C`), so
  the wrong-side bubble read that slot's overlay string; the pair shares one bubble mechanism,
  so the correct side read its partner `0x6DF5CC`. These two are old-corpus claims - this pass
  gives them their first on-screen proof.

## What stays OPEN (the rule bites here)
Pass 158 closed the round-9 JP feedback sighting ("正解です。") by repointing `0x6DEBBC`
("Correct.") and verifying the repoint **in the ROM bytes**. Under the new rule that is
insertion evidence, not closure, and the attribution is in fact ambiguous: the rendered
"Correct." could come from `0x6DF5CC` (old corpus) or `0x6DEBBC` (pass 158 claim) - both are
"Correct." - while the rendered "Wrong." pins the wrong side to `0x6DF60C`. The 0x6DEAA0
family (`0x6DEBBC` / `0x6DEBC8` "Incorrect.") therefore draws in a context no route reaches
yet. **Open item:** rendered-text proof for `0x6DEBBC`/`0x6DEBC8` (find the drawing context,
or attribute the quiz pair by read-watchpoint on the two slot words during the feedback
frames - the ramwp recipe in `docs/re/ramwp.md`).

## The marker experiment, and its trap
Attempt to attribute `0x6DEBBC` on a scratch: copy the corpus, mark `0x6DEBBC` -> "ZMARKCOR!",
`tools/textins.py` over the JP base -> `work/quizprobe/marker.gba`, re-run the proven route.
The scratch **diverged**: at f33692 - feedback on the built ROM - the marker run still showed
lesson 1-3 dialogue ("but as the game goes on, some points become illegal plays."). Cause: a
textins-only scratch lacks the gfx/engine-code stages, so the built ROM's frame map does not
transfer. Experiment abandoned; the trap is recorded in the route header. Decisive next step
for the open item: read-watchpoints on the built ROM, or a full-pipeline scratch with the
marker corpus.

## Gate
`python3 -X utf8 tools/check.py` green (see the commit message for the count).