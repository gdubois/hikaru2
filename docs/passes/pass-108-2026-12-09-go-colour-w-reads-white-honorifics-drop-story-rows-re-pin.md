## Pass 108 (2026-12-09): go-colour W reads White, honorifics drop, story rows re-pin

The text pass for the 2026-12-09 playtest feedback - no engine work; the only committed bytes are the
text overlay. The user's go-colour and honorific rulings (decisions 34/35, extending decision 28's
expand-wherever-possible direction) land across the corpus, the problem course reverts to the short
move notation it is written in, and the screen battery re-pins against the new story text.
`text/EN/slots.tsv` is final at **7382 slots** (blob `6eb57dee…3b71a`, re-pinned in
`tests/test_slots.py`); the build is `062e6a29…` (16,777,216 B), overlay in the `0xFB4488` tail.

- **Go colours are proper nouns (rule 22, decision 35).** A standalone go-colour `W`/`B` reads
  `White`/`Black` everywhere the surface budget allows - **614 slots** expanded (`work/edits.json`).
  The short form survives only where the field cannot hold the word, and each such case is logged in
  `docs/style-guide.md`. Two deliberate deviations, recorded in decision 35: quantity forms
  (`1W`->`1 White`, `2B`->`2 Black`), and both W's at `0x7A7430` ("This White 1 and the↓White △ are
  said to↓be connected.") read `White` rather than staying in move notation.
- **Honorifics dropped (decision 34, reversing ruling 3 + stripping rule 19's honorific clause).**
  Every `-san`/`-kun`/`-chan`/`-sensei`/`-sama` goes - **215 slots** (`work/honorific_plan.tsv`);
  register and word choice carry the relationship instead (rule 12). `san-san` (三三, the 3-3 point)
  is a Go term, not an honorific, and stays. The honorific fragment slots `0x687428`/`0x68742C` +
  their selectors `0x6880AC`/`0x6880B0` ship empty (the name composer tolerates empty fragments).
  Rule 7 inverted in place in `tools/shared/TRANSLATION-RULES.md` - the shared rule set now runs to
  rule 22 - committed + pushed to the shared package (`dc43fe3`) per the standing order, so game 1
  inherits it.
- **Problem course reverted to short B/W (decision 36).** The 50 tsumego analysis lines
  `0x778934`-`0x77FE20` are written in short move notation (`W2`, `B1`, `W 4`); the narrow analysis
  lines cannot hold `Black`/`White` without overflowing, so the rule-22 expansion is reverted there to
  match the notation - logged in `docs/style-guide.md` (a wider analysis box is a layout pass, not a
  copy fix).
- **KONAMI default name blanked (decision 29, superseding 24).** The name-entry strip `0x0245CC` +
  the saved-card CPU row `0x0254E8` ship with empty values; the row count stays 7382 (the trailing
  tabs are required).
- **Battery re-pinned.** `tools/qa_shots.py --update-baseline` moved exactly two pixel rows - the
  campaign story drift: `campaign_story` 2289->1687 px and `campaign_tutorial` 1337->1264 px (the
  other 23 rows unchanged), both 0 kana. Four user bug-evidence `build/*.ss0` states
  (`line_feed_overflow`, `truncated_text`, `w_instead_of_white`, `w_instead_of_white_2_new_line`) are
  newly pinned at 0 kana in `tools/qa_kana.tsv`, joining the eleven already pinned. The kana gate runs
  BEFORE the pixel gate in `qa_shots.py`, which is why the first `--update-baseline` run surfaced no
  BASELINE lines.
- **Gate fixes (this session).** `tools/enwidth.py` `LOW_FIELDS` gains the problem-course who-wins
  pills (`0x6DF4E4`/`0x6DF4E8`, 黒/白 -> `Black`/`White`): the answer field ships its sibling
  `Tie (draw)` (`0x6DF4EC`, 10 cells), so the 2-cell single-kanji JP proxy was under-counting - a
  false positive, not an overflow (the full-width `Ａ/Ｂ/Ｃ` answer-label pills are not colours and
  correctly stay short). The enwidth CLI now exits 0. `tests/test_slots.py` overlay snapshot re-pinned
  to `6eb57dee…` (7382 rows).
- **jp_backlog: 43 slots still JP**, every one benign/ACCEPTED in `docs/re/jp-backlog.tsv`
  (fullwidth-digit + kana glyph tables, printf templates, layout separators, 百/千 counters, コナミ
  logo refs); the honorific pool + KONAMI rows now read empty.

Verification: full gate **512 passed / 12 skipped** (`wsl python3 -X utf8 tools/check.py`);
`tools/enwidth.py --inline` reports 0 over-budget slots (exit 0). The campaign-story layrun smoke reads
13 slots English with zero raw ①/② placeholder marks reaching the screen (the ① player-name
placeholder is expanded before display - proven at `0x714C5C`); name_entry reaches f1015. The
tsumego/quiz screens have no proven route, so their state is text-level (the accepted standard for
those surfaces).