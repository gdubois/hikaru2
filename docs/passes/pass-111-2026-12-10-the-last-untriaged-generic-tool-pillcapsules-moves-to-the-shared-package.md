## Pass 111 (2026-12-10): The last untriaged generic tool - pillcapsules moves to the shared package

## What moved

`tools/pillcapsules.py` (pass 96's rule-16 capsule-interior measurer) was the one `generic` row
post-dating the pass-91 triage: `coupling.py` listed 28 generic candidates against the 27 documented
stays in `docs/re/tool-seam.md`. The tool bakes nothing - the shot and the box table are arguments -
so it joins the package as `tools/shared/tools/pillcapsules.py` with `tools/tests/test_pillcapsules.py`
(a capsule wider than its canvas, letter ink that must not split the face run, and the CLI row
rewrite). This repo's copy is deleted; the four live references repointed (`tools/pillboxes.py`,
`tests/test_gfx_freeplay.py`, `docs/qa/pillboxes.tsv`, `docs/status.md`). The pass-96 log keeps its
original paths - it is history.

## The push met game 1

`origin/main` had moved the same morning: `5524538` added gfx_unstage, tsvverify, sspal and
gfx_strippng (hikaru 2026-12-10) and bumped the README index. Rebased on top (`f12d14d`, pushed):
both index additions kept. The README's tool count had been stale for a while - 41 against a 52-row
table - and now reads 58, the measured row count; `gfx_canvas`, indexed nowhere until now, gained
its row.

## The collision the merge exposed

`5524538` also carried `tools/tests/test_gfx_unstage.py`, and this repo - seeded from game 1's
machinery - already had `tests/test_gfx_unstage.py` testing its own copy of the tool. Same basename,
two pytest roots: the gate died at collection ("import file mismatch"). Resolved by mirroring game
1, which had already made the tool a package tool: `tools/gfx_unstage.py` became the ten-line shim
(the `dmawp.py` pattern), and this repo's test was deleted - the package's copy is byte-identical
bar the tool path, so the logic stays pinned where the code now lives. Game 1's seam row for the
shim reads `generic`; this repo's now matches.

## Proof

- Package suite: **209 passed, 1 skipped** (game 1's seven new tests included).
- `coupling.py` after both moves: **142 tools / 28 generic - the 27 documented stays plus the
  gfx_unstage shim - zero untriaged**; 44 tests, 30 asserting shipped addresses; 110 of 186 files
  juggle `sys.path`.
- `docs/re/seam.tsv` regenerated (the documented post-move step); the package index rows equal the
  package's `.py` count, 58 = 58.
- Full gate green from the committed tree (`tools/check.py`).