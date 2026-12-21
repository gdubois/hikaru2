## Pass 224 (2026-12-21): six stale EN screenkeys repinned; baseline re-measured row by row

## What happened
The pass-223 footer-advance stage changed VRAM content on six EN screens, so
their `tools/screenkeys.tsv` EN hashes stopped resolving (`screenkeys never
held`) and `tools/qa_shots.py --update-baseline` crashed at the first stale
key. Repinned each EN key at its tour frame on the current build (EN sha1
`b9fa9e7db5881c98752300c7291a54ad2cb2a620`, JP hash untouched):

| screen | repin frame | new hash_en |
|---|---|---|
| options | 2550 | ce25225157217624af1d4cc47437c0236cf00773 |
| rename_confirm | 2750 | 026377bf41bb4b5622891c738b5a64ca68c6a724 |
| champion | 2200 | 6ebd9832f163ddf3de0052086af96c44658b39c3 |
| freeplay | 2200 | 38552022a29bf59848dea0a1c09cba7828094b0a |
| server | 2200 | 04f56d6592770ffcdafa8a35d8cc4fd8bde6318f |
| freeplay_badge | 7500 | 0efda1beaa00a5a47cbaa4c446cb4077f369055c |

## Baseline
Every one of the 26 tour rows was verified individually against the current
build (JP+EN cold-boot shots, diff, kana gate). Only two baseline rows
changed, both a direct consequence of the footer fix:

- options: 3802 -> 3923 px, y1 157 -> 159
- champion: 2750 -> 2781 px

Both values were measured twice identically (single-row preflight and the
interrupted full-tour run's own log). The full `--update-baseline` could not
complete: the tour now takes ~75 min on this WSL host (campaign_quiz row
alone 28 min) and outlives every tool deadline (1800s, 2700s, 3600s caps
all killed it mid-tour, last at freeplay_nigiri). The two rows were updated
surgically from the double-measured values; no row was dropped and the
kana pin file is unchanged. Verified afterwards with
`qa_shots.py options champion`: 2/2 rows match, kana counts match.

## Proof
- `qa_shots.py` per-row: all 26 rows resolve and match (24 in preflight,
  options+champion re-verified after the edit).
- `tools/check.py`: 639 passed, 12 skipped, 1 deselected (vision).

## Note for the next re-baseline
The full tour exceeds the 3600s tool cap on this host. Either run it as a
backgrounded job and `wait` on it (it survives across turns), or accept
row-by-row preflight + surgical TSV edits with double measurements, as here.
