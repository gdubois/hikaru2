## Pass 39 - the EN overlay grammar moves into one module: read_slots and the sanctioned sets (2026-11-26)

### Scope

Refactor only - no new feature, no lint added, no CLI or table change, no reformat. The
space-preserving override parser for `text/EN/slots.tsv` (`slot<TAB>english`, `#` and blank
lines skipped, the value's own trailing spaces kept because the engine copies the result
fragments in halfwords - pass 28) was hand-copied in four places: `tools/textins.py:34`
(`read_overrides`), `tools/enwidth.py:127` (`audit`), `tools/g1align.py:47` and
`tests/test_enwidth.py:36`. It now lives once in `tools/slots.py:read_slots`, and the three
sanctioned lists that existed only inside the test file (`LOW_KEEP` 21, `BLOCK_TABLES` 37,
`TUTORIAL_TABLES` 53) moved with it as module data. Callers: `textins.read_overrides`,
`enwidth.audit`, `g1align.main` and `tests/test_enwidth.py` all import it; every CLI keeps its
flags, exit codes and output.

Pass-28 wrote "the `LOW_KEEP` list in `tests/test_enwidth.py`" - the list is now `tools/slots.py`,
same ids, same membership; the test imports it and still asserts the low-band remainder equals it
exactly. (`BLOCK_TABLES` counts 37, not the 47 the brief carried; moved verbatim, count pinned.)

### What the four copies actually differed in

Measured on the shipped file: 7295 data rows, 21 blank lines, 0 indented comments, 0 tab-less
content lines, 0 CR bytes, all slot tokens `0x` + uppercase hex (7273 six-digit, 19 five-digit,
3 four-digit), 0 duplicate slots.

- **textins vs enwidth: byte-identical rules** (`not line.strip() or line.startswith("#")`;
  `line.rstrip("\r\n").split("\t", 1)`; `int(slot, 0)`). Those verbatim rules became the module.
- **The test copy** stripped the whole line before splitting (`line = line.strip()`), so it also
  skipped an *indented* `#`, which the other three do not. The file has none, so today the
  parses agree; the module keeps the textins/enwidth rule, i.e. the gate now reads an indented
  `#` as a malformed data line instead of a comment. Flagged rather than silently unified.
- **g1align** skipped with a different rule (`#` or no tab - equivalent here: every blank line is
  tab-less, every data row has a tab), did not strip `\r`, and kept the slot as a *string*
  (`slot.strip().lower()` for its JP lookup, the file's own token in its report). With int offsets
  from the module its `jp_by_slot` is int-keyed (`int(row[1], 0)`; 0 unparseable tokens across
  `text/*.tsv`) and the report prints `0x{slot:06X}`, so a four- or five-digit token would now
  print zero-padded. Today's report is byte-identical - 12 shared JP strings / 2 wording diffs,
  stdout diffed against the pre-change run. The `\r` divergence is unreachable either way:
  `open(encoding=...)` universal newlines already turns `\r\n` into `\n`, so `rstrip("\n")` and
  `rstrip("\r\n")` cannot differ (and `* text=auto eol=lf` keeps the tables LF-only).
- **Duplicates are kept as rows, not folded into a dict.** The contract sketch said
  `{slot: value}`, but two consumers need duplicates: `enwidth.audit` reports
  `duplicate slot (also: ...)` and `test_no_duplicate_slots` counts them - on a dict that gate is
  vacuous. `read_slots` therefore returns `[(slot_offset, value)]` in file order, which is also
  exactly what `textins.read_overrides` needs (it inserts every row, so a duplicate slot gets
  both strings placed and the last pointer wins).

### Proof

`tests/test_slots.py` (new): a full-file parse snapshot of `text/EN/slots.tsv` (row count plus
the sha256 over every `(slot, value!r)` pair - `0ec745fa…f81c7`), the pass-28 trailing-space rows
(`0x017058 == "B "`, `0x01705C == "+Res"`), the comment / whitespace-only / embedded-tab /
duplicate-row rules on a temp fixture, and the three sanctioned lists' sizes. Against HEAD's
`tests/test_enwidth.py`, `read_slots` parses the shipped overlay to the same 7295 pairs and the
moved lists compare equal; `tools/g1align.py` stdout is unchanged. `tools/check.py` is green
apart from `tests/test_statussplit.py`, which lists this file (and pass-38's) as a pass file not
yet in the `docs/status.md` Pass log - the log line is the coordinator's, not this commit's.
