## Pass 119 (2026-12-12): the rewrap gate joins pytest, the width model is cp932 bytes, and enwidth is the authoritative fit check

The user asked for a full review of the overflow round and a review of the flow of all
dialogues. Five review findings, all fixed; the dialogue audit came back clean.

## Fixes

- **`tools/rewrap.py:162` dead branch**: `if cat == "ok" or new is None and cat ==
  "reflow"` - a "reflow" verdict always carries new text (a re-flow that produced no
  different string would have been classified "ok"), so the second clause is
  unreachable. Reduced to `if cat == "ok"`. `--report` output identical (754/754 ok).
- **`tools/textfit.py` width model**: `hw()` counted `ord(c) > 0x2000` as 2 cells,
  undercounting cp932 characters below U+2000 - the printer's width model is cp932
  byte length (`enwidth.cols`), and U+0414 (the heart icon, pass 114) is a 1-byte
  cp932 char that the old rule charged 2 cells for. Now
  `sum(len(c.encode("cp932")) for c in s)`. Sweep classification on the current
  corpus is unchanged (329 hits, same counts) - the divergence is latent, not
  active, but the next icon below U+2000 would have tripped it.
- **`tests/test_rewrap.py` (new, 6 tests)**: `dp_wrap` breaking invariants (never
  exceeds the 22-cell budget, keeps word order, single unfixable word -> None,
  prefers sentence-end breaks) plus the **corpus fit gate**: every problem-region
  slot must classify "ok", so a slots.tsv edit that overflows the 22x3 bubble now
  fails pytest - the invariant `rewrap --report` otherwise checks by hand.
- **`tools/README.md`**: the tool map was missing all seven text-corpus tools
  (`textex.py`, `textins.py`, `jptwin.py`, `slots.py`, `enwidth.py`, `textfit.py`,
  `rewrap.py`); the review had only flagged four. New section "Text corpus: extract,
  insert, fit-audit" documents each.
- **Pass-118 parity wording corrected**: "the JP originals measure >= EN" was a
  blanket claim over all 329 hits, and at least one counterexample exists:
  `0x6DFE0C` "Now, what will you do?" measures JP 18 < EN 22. It fits because the
  briefing bubble is 26 cells (enwidth `INLINE_SURFACES` 0x6DF5CC-0x6DFEE8), wider
  than textfit's generic 19-cell choice proxy that flagged it. The pass entry now
  says most hits are parity and names the measured audit as the authoritative check.

## Dialogue-flow audit (the user's ask)

- `tools/enwidth.py` default (pointer-table slots: per-line JP parity + per-line
  budget) and `--inline` (inline surfaces at MEASURED geometry: 26-cell briefing,
  22x3 problem bubble, 30-cell paginating story bubbles, 10-cell label boxes,
  low-band fields, 64-record layout buffer, name-token billing): **0 over-budget
  slots corpus-wide in both modes**, exit 0.
- `rewrap --report`: problem region 754/754 ok, reflow 0, rephrase 0.
- `textfit`: CLIP=0 (no text lost on any surface); 329 triaged hits unchanged.
- No text changed this pass, so the built ROM is byte-identical to the pass-118
  build (sha1 `37c19498...`) whose battery (kana 43/43, baseline 25/25) and smoke
  results stand; no rebuild or re-shoot needed.

## Verification

- pytest touched area: 28 passed (test_rewrap new x6, test_textfit, test_enwidth,
  test_slots, test_statussplit); full `tools/check.py` green.
- `rewrap --report` and both enwidth modes re-run after the edits, outputs above.