## Pass 225 (2026-12-21): survival course panel fixed in the EN format slots; vision gate green on all 13 screens

## What happened
The pass-222 open bug (survival_course panel: `9`, `2 strB`, `no komi` vs JP
`九路盤` / `２子・黒番` / `コミなし`) was a translation defect, not a composer
defect. Cold-boot RAM dumps at f4600 on both ROMs pinned the staged fields
at `0x02020BF0`/`0x02020C00`/`0x02020C10`: JP `九路盤` / `２子・黒番` /
`コミなし`; EN `9 ` / `２ stnB` / `no komi`. The composer is a plain
`sprintf`-family format pool (no literal pointers to the strings; the
numeral composer `0x08034374` fires only at boot). The EN formats dropped
the suffixes:

- `%s路盤` (slots `0x019B00`, `0x01A214`, `0x02E0A8`, `0x035958`) was `%s`
  -> now `%s-board` (all four copies; board-size displays everywhere).
- `%s子・` (slots `0x019B64`, `0x01A278`) was `%s stn` -> now `%s stones `
  (trailing space preserved by `slots.read_slots`); the following `黒番`/`白番`
  slots stay `B`/`W`. First attempt used `Black`/`White`: the line overflowed
  the panel's rounded right edge (`lack` crossed onto the frame), so the
  abbreviation stays. At ~6 px/char advance the panel fits ~14 chars; the
  numeral keeps its fullwidth advance, which is why the line reads
  `9 -board` / `2 stones B` - the same cell layout as JP.

`survival_course` was also missing from `docs/re/vision-screens.tsv`
despite pass 222 flagging it. Added (route `survival_course.txt`, f4600,
poke `800:0x0202A9A8:6`, panel-lines + no-Japanese questions).

## Vision gate
`tools/vision_qa.py drive` (all 13 rows, build sha1 `6aaf364a...`), judged
as a session judge (`omp-judge`) and bridged with `record --answers
work/qa/vision/answers-pass225.json --model omp-session-judge`; `gate`
exits 0. 47 verdicts, all PASS, including the name_entry_pill video
sequence `v1100` (pill fills one char per press, 4 -> 6, cursor tracks).

Judging caught three stale inventory frames the prior build's verdicts had
passed by misread; all re-pinned to settled frames and re-driven:

- `tutorial_bubbles` 14640 -> 14800: f14640 is mid-typewriter (dots only);
  f14800 settles both lines.
- `quiz_choices` 32600,33096 -> 33150,33400: neither old frame draws the
  A/B/C capsule (it renders at the cursor point only after a move press);
  the `B` capsule is settled at 33150-33400.
- `rename_confirm` answer buttons touch the right edge in EN as they do
  the JP layout's box; text fully legible - PASS retained.

## Proof
- Cold-boot `mgba_run` f4600 on the new build: panel reads `9 -board`,
  `2 stones B`, `no komi`; no overlap, no Japanese.
- `tools/vision_qa.py gate`: PASS.
- `tools/check.py`: 639 passed (overlay snapshot hash in
  `tests/test_slots.py` refreshed for the 6 changed slot values).
