## Pass 169 (2026-12-18): the unbypassable vision gate lands as tooling, and the inventory loses its mid-animation frames

## What happened
The user ruling of 2026-12-18 ("code tests do not replace proper LLM vision on every single
screen that had an issue flagged against it - make that a rule you can't bypass ... make sure
these LLM vision tests are automated") was built in passes 167-168 but only ever existed as
working-tree tooling. This pass lands it: `tools/vision_qa.py` (drive / judge / record / gate /
all), `tests/test_vision_qa.py` (inventory well-formedness, gate sha-match, backend precedence,
judge end-to-end against a stub server), `docs/re/vision-screens.tsv` (the 9-screen inventory),
and the AGENTS.md "Vision proof is unbypassable" + `docs/coding-standards.md` "Unbypassable
vision gate" clauses. `tools/vision_qa.py all` is the one-command automation: cold-boot shots
on the build ROM, LLM-vision judge of every checklist question, gate on the build sha.

## Inventory corrections this pass (probes, not guesses)
- `name_confirm_dialog` drops f1660: the confirm dialog is still sliding in at that frame
  (pass 168's per-step shots); f1700 is settled and stays.
- `rename_confirm` drops f2650: mid-animation; f2750 settled and stays.
- `classroom_title` moves f4760 -> **f3060**. Re-probe on `campaign_tutorial`
  (`work/qa/cls_title*`, `work/qa/cls_banner`): f4380-f4760 carry only story-dialog
  typewriter - the room name is the **transition banner**, and the settled card is f3060
  ("HAZE JUNIOR HIGH / SCIENCE ROOM", two lines of 5x7 caps, legible at 1x = the pass-123
  fix). The old row asked the judge about a screen position where no title exists at all.
- `name_entry_pill` checklist question 3 now names the failure mode out loud: "legible
  half-width Latin letters or digits ... no zigzag, bar-like, fused or garbage marks".
  The round-8 judge read f1220's fused zigzag as PASS under the old wording ("not cramped
  and not full-width"); the wording must catch what vision actually sees.
- `freeplay_options_panel` history records the JP A/B verdict below.

## JP A/B kills the "banner over panel row 2" hypothesis
Shot the JP ROM on `freeplay_options` with the route's warp poke at f7900/8200/8400
(`work/qa/jp_banner`): panel row 2 is the Support / GO! / Rules tab strip with arrow chrome -
identical layout and row count to the EN build (title / tab strip / two ON-OFF rows / footer).
The "sliding marquee overlapping row 2" reading of the EN shots was wrong: it is static tab
chrome, shipped Latin in the JP ROM already. Not a bug; no change.

## New facts for the open bug-2 RE (pass-166 recipe (a), completed)
- The name-glyph fill routine head is **0x0800726C** (Thumb, `push {r4,r5,r6,r7,lr}`) and has
  **zero BL callers in the whole ROM** (callerscan with the corrected mask): it is entered via
  register/pointer. Caller scans are a dead end.
- Pass 166's "literal pool at 0x080072C6-0x080072D2" claim is **withdrawn**: those bytes decode
  coherently as a ldm/stm copy loop. Linear capstone disassembly from the head is clean through
  0x0800734A. The real pool words are 0x0800734C (0x0201C7A0), 0x08007350 (0x0807F0C0),
  0x08007354 (**0x040000D4 = DMA3 SRC**), 0x08007358+.
- DMA3 programming in the per-chunk loop 0x08007306-0x08007348, chunk i (r4):
  SRC = `[sp+0x58] + (i<<12)`; DST = `0x06000000 + (i<<12) + (([sp+0x50]+[sp+0x54])<<6)`;
  CNT = `(((r9<<6) - (i<<12)) >> 1) | 0x08000000` with line count `(r9+0x3f)>>6`;
  `[sp+0x58]` = r5 = the routine's stack-pushed `[sp+0x88]` argument, `[sp+0x50]` = r1,
  `[sp+0x54]` = r3 (saved at 0x08007278/7C/94); status wait loop at 0x0800733C.
- Recipe (b) (per-press corrected vramfull diffs, press vs press+30 vs press+48) is dispatched
  with these formulas as fixed inputs; the source window solve is its acceptance.

## Suite
`tests/test_vision_qa.py` 6 passed; full `tools/check.py` green at commit time (pre-commit hook).