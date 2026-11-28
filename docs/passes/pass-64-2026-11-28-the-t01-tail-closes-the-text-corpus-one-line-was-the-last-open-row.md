## Pass 64 (2026-11-28): the t01 tail closes the text corpus - one line was the last open row

### Scope
Close the last open `text` row of `docs/text-index.tsv` (t01: the 101 extracted conversation
tables). Mechanically diffed every extracted slot (7,379 unique, `text/*.tsv` ptr/rec/inline rows)
against `text/EN/slots.tsv`: the gap was 78 rows, of which 77 are sanctioned keeps (the 39
non-empty `6D7774` control stubs, 3 `6D0498` nigiri rows JP ships in English, the 35 `687404`
label-pool tokens kept JP by the pass-21 ruling - 洪秀英 + digit/counter glyphs). One real row
remained: `0x6D7B50 スヨンとの約束が↓あります` (pass 13's 4-table remainder - its 105 `6F7320`
rows had shipped in a later batch).

### Change
- `text/EN/slots.tsv`: `0x6D7B50 -> A plan with↓スヨン` (the nine sibling schedule rows
  `0x6D7B2C`-`0x6D7B4C` already read `A plan with↓<name>`; katakana name kept per the shipped
  `0x74924C` precedent). Fits the JP budgets (11/16, 6/6); no g1 reuse (game-2-only line).
- `tools/textgap.py` (new, kept probe): extracts-vs-overlay diff with the sanctioned exclusions
  encoded; exit 0 == corpus closed. `gap 39 (of which 39 are 40 6D7774 stubs); rest open: 0`.
- `docs/text-index.tsv` t01 -> `shipped`; `tests/test_slots.py` snapshot re-bumped to 7,296 rows
  (`f010f870…`), `docs/text-index.md` regenerated.

### Gates
`pytest tests/test_enwidth.py tests/test_textex.py tests/test_slots.py tests/test_textindex.py`
green. `enwidth.py` bare-run still exits 1 on the 120 pre-gate batch-1 rows (deliberately shipped
into wider proven boxes; unchanged by this pass - the block tests + ranged runs are the gate,
per pass 12/13 practice; the gap tool makes that mechanical).

### Text phase status
Extraction 213/213 byte-exact + coverage 0 unaccounted; overlay 7,296 rows; `textgap` 0 open.
The text translation queue of the pass-62 plan is CLOSED.
