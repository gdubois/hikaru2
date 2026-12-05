## Pass 100 (2026-12-05): Playtest round 2 - name entry pills and dialogue wrap

Findings doc for the 2026-12-05 user playtest round; appended as the work lands.

## User report (verbatim, 2026-12-05)

1. "at name selection, make the old kana buttons impossible to select (not just
   disabled). Remove the now unused pills as well, they should not be drawn."
2. "Also when at all possible, do not use "W" and "B" in the text, use "White"
   and "Black"."
3. "Also review and fix all the text: use proper hyphenation (don't cut words);
   there are numerous overflows."
4. "in many dialogs, the text goes to the next line without reason."

## Findings before dispatch

### Name entry (complaint 1)

- Rulings 13 + 23 already killed kana *input*; e05 (`patches/code_kbddefault.tsv`,
  pass 47) only moved the **defaults** to alnum: init stores `+0x22` (char-table
  selector @ `0x0202A9CA`) = 2, and the art object's stream op at `0x086FB6AC`
  sets setup field 5 (`0x0202C2C6`) = 2 before its F9 switch (`0x08086FB6E4`,
  bodies `0x08086FB6F8/718/738`, per-panel subscripts `0x086FB480/4A8/4D0`).
- Pass 50 blanked the HIRAGANA/KATAKANA pill *labels* (face index 6, capsules at
  x 116/152/188, 36 px wide, y ~112-127, shared 2-px bevel bar between adjacent
  capsules); pass 68 painted out the highlight-capsule JP words
  (`gfx_nameentry_pillwalk.tsv`). The capsules themselves are still drawn, and
  the pill A-press handlers (`0x08036EAC/EB8/EC4`, armed by cursor zone
  `+0x20`) still select them - ruling 23's "not drawn / cannot switch" is only
  half-done. This pass finishes it: engine lock + capsule removal.
- Screen animation check: `work/qa/p100/diffshots.py` on the current build,
  f1015 vs f1850 (`tools/routes/name_entry.txt`): 98 px differ, all in
  x[38,56] y[27,40] (portrait/toggle blink). The pill row is static - no
  blinking highlight to chase there.

### Text corpus (complaints 2-4)

- Overflows: `python -X utf8 tools/enwidth.py` reports **117 over-budget slots**
  (full list `work/qa/p100/enwidth_all.txt`); distribution: 0x30000:2,
  0x680000:12, 0x6B0000:27, 0x6C0000:27, 0x6D0000:49. The pytest gates only
  cover BLOCK_TABLES/TUTORIAL_TABLES/inline surfaces, which is why these never
  gated. Examples: `0x6D0548` "A hit.↓Your opponent has the first move."
  line 2 = 33 cells into a 16-cell field; `0x682B2C` "INSEI EXAM PREPARATION".
- "Next line without reason": the ↓ positions are inherited from the JP layout
  (`0x6D0510` JP `はずれです。ボクが↓黒をもちます。` -> EN `A miss. I'll↓take the
  black stones.`), so English sentences break where Japanese broke them, with
  room to spare. Same root class as the overflows: the wrap was never re-done
  for English.
- W/B: ~200 standalone `W`/`B` hits in `text/EN/slots.tsv`, overwhelmingly the
  tsumego/analysis families (0x75D1xx-0x77Exxx: "The W stones connected",
  "W wins by 7 moku."). Not all are color words: rank-record `W%2d L%2d D%2d`
  is wins/losses/draws (0x2DC8C family), `B type` (0x75C68C) is a problem
  category, move labels `B1`/`W2`/`△B` are diagram notation (glossary line 126),
  and `0x017058` is the pinned result fragment `"B "` (fragment system swallows
  the next fragment; `tests/test_enwidth.py` pins it). Expansion must be
  case-by-case against the line budget - recorded as decision 28.
- Hyphenation: 800 EN lines contain `-`; the audit found no manual
  hyphen-broken words so far - the "cut words" symptom is the engine breaking
  over-long lines mid-word (lesson bubbles, 22 cells, break mid-word by design)
  and the 117 overflows. Fix = rewrap at spaces so nothing overflows; hyphenate
  only where a single word cannot fit a line at all.

## Plan

- Worker `NameEntryPills`: engine lock (cursor cannot select the kana pills,
  mode cannot leave alnum) + capsule removal from the draw; scratch-ROM proof
  with input-mash route + watchpoints on `+0x22`/field 5.
- Worker `DialogueWrap`: fix the 117 overflows, remove reasonless ↓ breaks
  (re-wrap per surface width), expand color W/B -> White/Black where the budget
  allows, hyphenation audit; glossary line 126 updated; enwidth gates extended
  to the whole corpus if clean.
- Coordinator: decisions.md 28, this doc, build + battery + smoke + commits.

## Cross-repo reference: game 1's name-entry lock (2026-12-05, user directive)

The user pointed at the game-1 repo (`../hikaru`) doing the same ruling-23 job
on its name-entry keypad, and told us to look at that work (read-only; another
agent has uncommitted changes there: `patches/nameentry_keys.tsv` + the
`build.py` stage row). The transferable playbook:

- **Two-layer lock** (`../hikaru/docs/re/name-entry.md` + `patches/nameentry_keys.tsv`):
  - **Layer A - data-only neutralisation** (game 1 pass 70, shipped, 5 bytes):
    repoint the mode-table slots (row table `0x08145190` slots 0/1 -> the alnum
    row) and the kana bodies' art operands -> the A-Z art record, so a stray
    mode value still types latin and draws A-Z; after the patch the kana
    table/art addresses had **zero** ROM references (counted by literal scan).
  - **Layer B - cursor unreachability** (game 1's uncommitted
    `nameentry_keys.tsv`): rewire the RIGHT-walk branch to jump over the dead
    cells (col 6 -> OK col 13, `bls`->`blt` + `adds`->`movs r0,#13`), plus a
    snap/eject at the common move exit throwing dead cols 7-12 back to col 6
    (4 THUMB rows, the row-normalise block nopped).
- **Proof protocol**: `ramwp.py` watchpoint trace; the **worst-case poke test**
  (`--poke` parks the cursor on a dead kana button, real A press, WRAM dump +
  shots - JP types カ, patched stays A-Z/latin); exhaustive write-site
  enumeration with `tools/disasm.py --xref ADDR`; post-patch zero-reference
  scan; downstream acceptance (a latin name completes the scene).
- Forwarded to `NameEntryPills` with the mapping onto game 2's addresses
  (`+0x22` / field 5 / composer `0x08036F7E` / F9 bodies `0x08086FB6F8/718/738`);
  no addresses transfer (game 1 = EWRAM keypad object, game 2 = art-object
  pills). `tools/disasm.py` needs `python -m pip install capstone` here.

## Name-entry lock - delivered state (worker `NameEntryPills`, integrated by coordinator)

Deliverables (worktree; coordinator commits): `patches/code_kanaoff.tsv` (e08, 9 in-place rows -
Layer B walk/SELECT lock + Layer A data backstop; per-site rationale in the TSV header),
`tools/gfx_nameblob.py` `REMOVE` rect + regenerated `patches/gfx_nameentry_pills.tsv` (1101 bytes,
both kana capsules -> panel grey, zero overreach), `tools/routes/name_entry_mash.txt` (the 1706-frame
proof route), `tests/test_code_kanaoff.py` (new, 5 tests) + `test_gfx_namepill3.py` /
`test_gfx_nameblob.py` (updated to the new contract; proven non-tautological against the old stage),
and the submodule `plate_core.py` LF fix. The engine map + full proof live in
`docs/re/name-entry.md` (indexed in `docs/re/README.md`).

Second vector found and killed: SELECT cycled the char table 2->0->1->2 wherever the cursor was,
with no pill row involved - the gate at `0x08036DE0` is nopped. Post-patch the selector's only
writers store 2 (ramwp: each mode word written exactly once under the mash route, 2->2 no-op),
and the kana tables have zero ROM references (pointer scan pinned by a test).

Submodule (standing order - tested, committed in `tools/shared`, pushed, pointer bumped here):
three commits on top of game 1's `ab2a5e1`, tip `d8469da` (= `origin/main`). `d8468e9`:
`plate_core.py` `write_stage` now opens `newline="\n"` (the CRLF root cause; regression test
`tools/shared/tools/tests/test_plate_core_lf.py`). `a31c0ac`: fixes the pre-existing Windows-only
failure in `test_ss_obj.py` (the synthetic `/out` argv paths were built with `os.path.join`,
injecting backslashes the expected list lacks). `d8469da`: renames the package regression test
`test_plate_core.py` -> `test_plate_core_lf.py` - pytest collects `tests/` AND
`tools/shared/tools/tests/` into ONE module namespace (prepend import mode), and game 2 carries a
long-standing `tests/test_plate_core.py` (pass 37, pins the game-2 adapter data and stays), so the
same-basename package file aborted collection; the docstring records the repo-wide unique-basename
rule. Package suite at that tip: 110 passed / 1 skipped. `build.py` wiring (`code_kanaoff.tsv`
appended to the code block, end of the stage tuple - no write-range overlap with any other stage,
verified by the worker's `overlap_check.py`) un-orphans `test_every_stage_file_is_applied_by_build`.

QA follow-up (flag 3): the name_entry screens change appearance (capsules gone), so the
`qa_shots` name_entry / name_entry_female rows re-baseline after the build; `qa_tour.py` pins
shots f900/f1015 only.

## Dialogue wrap - delivered state (worker `DialogueWrap`, integrated by coordinator)

Deliverables (worktree; coordinator commits): `text/EN/slots.tsv` (7488 lines, byte-identical to
the worker's verified target `work/qa/p100/slots_new.tsv`; digest pin moved in `tests/test_slots.py`),
`tools/enwidth.py` (whole-corpus gate + the nameplate band), `glossary.md` line 126 (policy reversed
to "Black / White"), and the test updates. The durable wrap RE - measured surface geometry, the
layout-buffer record format and the engine's wrap-vs-drop rule - is appended to `docs/re/text.md`.

### The four complaints, resolved
- **Over-budget (complaint 3):** `tools/enwidth.py --en text/EN/slots.tsv` and `--inline` both
  report **0 over-budget slots** (was 117). The pytest gates now cover the whole corpus
  (`test_whole_corpus_within_budget`, both audit modes) and the nameplate band
  (`test_nameplate_band_is_ten_cells`: lowfield `0x6873E4/E8/0x687400` == 10, the pass-83 cap).
- **W/B -> White/Black (complaint 2, decision 28):** 673 expansions where the rewrapped line still
  fits its budget; 432 bare keeps; 21 false-expansion reverts (17 point-label/button corrections +
  4 from the comma/value-start scan: `0x79611C`, `0x7C4394`, `0x7B6818`, `0x7BCA80`; lines
  2370/2374 conservatively fully reverted). Blood-type `0x734540` fixed at source. Score/result
  families expanded (`0x02E2F4-0x02E410`, `0x035B1C-0x035C7C`, the pass-88 twins); the
  halfword-composed result fragments (`0x017058` "B ", `0x01705C` "+Res") are kept - test-pinned,
  no on-screen expansion proof.
- **Reasonless line breaks (complaint 4):** 115 hand-crafted over-budget / reasonless-down-arrow
  fixes. The break positions were inherited from the JP layout, so English broke where Japanese
  broke with room to spare; rewrapped per surface width.
- **Hyphenation audit CLOSED** (`work/qa/p100/hyph_check.py`): A=30 dash line-breaks, B=9 proper
  hyphenated-compound splits, C=4938 word-boundary wraps - **no mid-word cuts**; the "cut words"
  symptom was the engine breaking over-long lines mid-word, fixed by rewrapping at spaces.

### Surface geometry (measured, diagnostic build `work/qa/p100/diag.gba`)
Layout buffer `0x0202FA78`: records are (glyph u16, layout u16 = (Y<<8)|X), 6 px/char advance,
+13 px per rendered line. The engine WRAPS mid-word at the measured widths - it does not drop at
the lengths tested (drop presumably applies beyond a box's max rendered lines): speech bubble
138x36 px wraps at **18 chars/line**; bottom dialogue box 204x58 px at **30**; menu description box
146x28 px at **18** (2 lines shown). Craft rule: one line <= JP proxy columns AND <= the measured
box width; for the menu box the intersection is one line <= 18 cells.

### On-screen BEFORE/AFTER proof (freeplay_game, `after.gba` vs `before.gba`)
Route `tools/routes/freeplay_game.txt` requires the phase warp `--poke 800:0x0202A9A8:6` (route
header line 5) or the run desyncs (~37k-px diffs). WITH the poke the run is deterministic.
`work/qa/p100/diffshots.py` numeric diffs - every changed surface is a tight, text-localised delta;
every unchanged surface is 0 px:
- f3100 nigiri bubble 1 (`All right,` + break + `I'll take Black.` -> `I'll take Black!`): 898 px,
  bbox x[34,127] y[63,86] (bubble band).
- f4700 nigiri bubble 2: 350 px, bbox x[46,144] y[63,90].
- f5050 bottom box page 1 (`All right!` + break + `A win again today!` -> `All right! Win again
  today!`): 1092 px, bbox x[30,216] y[117,154] (bottom-box band).
- f3300/f4750/f5200 (nigiri animation + transitions) and f5450 (page 2, unchanged slot): 0 px -
  identical scene, confirms route determinism.

## Log

- 2026-12-05 report taken; recon above; both workers dispatched.
- 2026-12-05: user directive to consult game 1's name-entry work (`../hikaru`); two-layer lock +
  poke-proof playbook forwarded to `NameEntryPills`; recorded in the cross-repo section above.
- 2026-12-05: `NameEntryPills` delivered (engine lock + gfx REMOVE, all numeric proofs); coordinator
  wired e08 into `build.py`, pushed the three submodule commits to `origin/main` (rebased on game
  1's `ab2a5e1`), wrote `docs/re/name-entry.md`.
- 2026-12-05: `DialogueWrap` delivered (slots.tsv byte-identical to target, enwidth 0 over-budget
  both modes, hyphenation audit closed, on-screen pixel proof); glossary line 126 reversed.
- 2026-12-05: coordinator integration - fixed the text-index catalog (e08 row + g01 prose),
  regenerated `docs/text-index.md`, corrected the pass-doc engine id (e06->e08) and the package
  test name, fixed the pass-doc heading to the `## ` + slug convention; full gate green under
  `wsl python3 tools/check.py` (420 passed / 12 skipped).