# tools/worked_examples - game-1 lineage

Quarantined pass 41 (2026-11-26): the confirmed-dead game-1 machinery that the initial
seed carried from `../hikaru/tools/`. Kept as worked examples per ruling 10
(`docs/decisions.md` 10); never run against this ROM - every address in them is game
1's. Their gate is `../hikaru`, not this repo's `tools/check.py`.

Contents (dead as of pass 41, verified by grep: no reference from `build.py`, any
collected test, `docs/passes/` commands, or any live tool): `gfx_barwords.py`,
`gfx_bubbles.py`, `gfx_begpage.py`, `gfx_matchlabels.py`, `gfx_panel.py`,
`gfx_plate.py`, `gfx_labelpaint.py` (+ its sweep log `labelpaint_tiles.txt`),
`gfx_rankup.py`, `gfx_rankdown.py`.
