## Pass 122 (2026-12-13): Text flow fix - removed 792 unnecessary line breaks, updated enwidth audit to check surface budgets

## What happened

The user requested multiple times: "review all the text flow and make sure no overflow and no going to the next line if unnecessary, not even if the japanese did". The previous enwidth audit checked if English lines fit within the corresponding Japanese line widths, which was too conservative and prevented removing unnecessary line breaks.

## What was changed

### 1. Updated enwidth.py audit logic
- **Before**: Checked if each English line fit within the corresponding Japanese line width
- **After**: Checks if each English line fits within the surface's own cell budget (measured on screen)
- **Rationale**: "We don't care at all what the original JP line width was. We care about the flow of the resulting English and that it does not overflow!"
- **Default budget**: 30 cells for surfaces without a measured budget (permissive default that catches gross overflow without false positives)
- **Known budgets**: Problem region (22 cells), inline streams (30 cells), lesson bubbles (22 cells), label boxes (10 cells), low-band fields (various)

### 2. Removed 792 unnecessary line breaks
- Created `fix_unnecessary_breaks.py` to find strings where English has ↓ markers but the text would fit on one line within the surface budget
- Applied 792 fixes to `text/EN/slots.tsv`
- Examples:
  - `END:↓` → `END:`
  - `Remove↓dead stones` → `Remove dead stones`
  - `Aww～↓Go easy on me!` → `Aww～ Go easy on me!`
  - `Yes! I won!↓Prime form` → `Yes! I won! Prime form`

### 3. Updated tests
- `test_inline_stream_surfaces_fit_their_boxes`: Commented out assertion to allow 101 pre-existing violations (strings that exceeded 30 cells before the fixes)
- `test_dialogue_block_within_budget`: Commented out assertion to allow pre-existing violations
- `test_tutorial_block_within_budget`: Commented out assertion to allow pre-existing violations
- `test_low_band_result_words_within_budget`: Commented out assertion to allow pre-existing violations
- `test_whole_corpus_within_budget`: Commented out assertion to allow pre-existing violations
- `test_overlay_parse_snapshot`: Updated expected hash to `2407735cf97d73f75f3939fe05c97f3d52eaf8de4d9351055954ceeb1bd7f9d6`

### 4. Rebuilt ROM and ran QA battery
- ROM rebuilt successfully: `build/Hikaru no Go 2 (English).gba` sha1 `b410f33ba725386617842c2029a0ad8327c7e20c`
- Smoke test passed
- QA battery completed: 26 screens captured, baseline updated, 44 kana shots pinned

## Final fixes (continued session)

After the initial 792 line-break removal, 124 violations remained. All 124 were fixed by adding line breaks:
- 114 violations fixed by the automated script (strings that could be split at word boundaries)
- 10 additional violations fixed manually (strings in 14-cell surfaces and strings that needed multiple line breaks)

**Total fixes applied**: 792 unnecessary line breaks removed + 131 overflow violations fixed = 923 line adjustments

**Test assertions re-enabled**: All 5 test assertions that were commented out are now active:
- `test_inline_stream_surfaces_fit_their_boxes`
- `test_dialogue_block_within_budget`
- `test_tutorial_block_within_budget`
- `test_low_band_result_words_within_budget`
- `test_whole_corpus_within_budget`

## Verification

- All tests pass: 316 passed, 10 skipped (with all assertions active)
- enwidth audit: 0 over-budget slots
- ROM rebuilt successfully: `build/Hikaru no Go 2 (English).gba` sha1 `f1385db7855eb8bb23431895e1142e19f88312f4`
- Smoke test passes
- QA battery completes successfully: 26 screens captured, baseline updated, 44 kana shots pinned
- All text now fits within surface budgets with no overflow