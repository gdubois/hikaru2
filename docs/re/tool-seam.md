# The tool seam: this repo measured against the shared package

The shared package (`github.com/gdubois/gba-re-tools`, submodule `tools/shared`) holds the
game-agnostic tools and its README carries the split rules plus the per-tool index. **This file is
the other half: this repo's seam inventory and the per-tool stay verdicts.** It moved out of the
package README (pass 46, 2026-11-26) - the repo that can re-measure the rows owns them.

- Meter: `python3 -X utf8 tools/shared/tools/coupling.py`, run **from this repo's root** (it globs
  this cwd's `tools/*.py` + `tests/*.py`) - counts plus the generic candidate list.
- Class grammar: tools `generic | offset | offset,rom-name | rom-name`, tests
  `test-generic | test-offset` - defined in `tools/shared/tools/coupling.py`'s docstring.
- Inventory: `docs/re/seam.tsv` = the `--tsv` rows. Regenerate it after every tool move and check a
  moved tool against the row, not against memory:

  ```
  python3 -X utf8 tools/shared/tools/coupling.py --tsv > docs/re/seam.tsv
  ```

  (from this repo's root; pass 46's move was proven pure - regenerated rows byte-identical to the
  package's last `seam-hikaru2.tsv`, sha256 `3c81382e…b7ab397`).
- Current counts (2026-11-26, re-measured after pass 41, the pass-42 move, pass 43 and this move):
  **118 tools / 19 generic / 99 game-bound; 29 tests, 17 of them asserting shipped addresses (those
  stay with the game); 86 of 147 files juggle `sys.path` to reach `tools/`.**

**`generic` is a filter, not a verdict - here is the verdict (pass 42).** Moved: the 26 tools in the
`tools/shared/README.md` index (`hg03.py` and `hg03_sheet.py` included: container-format parsers, ROM
already an argument, nothing baked; `plate_core.py` joined in pass 42; `mgba_env.py` seeded at
extraction and grew the boot seam in pass 43). The 19 generic-classed rows that stay in this repo,
each saying so in its own docstring or here: the gate tools `check.py check_rom.py textindex.py
splitstatus.py skill.py` (one pinned `rom.sha1`, one `text-index.tsv`, one pass log, one vendored
skill folder); `rankprobe.py` (game 1's rank-banner tables are its worked example - a method for game
2, not shared tooling, ruling 10); the tools whose helper is repo-bound, the binding visible in the
line that imports it - `atlasmap.py` drives `mesen_qa.py`, `gfx_labelbands.py` imports
`gbagfx.py`/`gfx_labels.py`, `gfx_pairrender.py` imports this repo's `hg05.py`, and
`layers mgba_shots patchdiff poke ppu_regs ramgrab regscan ss_disp` import this repo's
`mgba_run.Session`; plus two that pass the filter only because their baked knowledge is a route and a
grammar, not an address - `gfx_blobpaint.py` bakes this repo's `name_entry` route, shot frames and
pixel threshold, and `g1align.py` cross-checks this repo's EN overlay against game 1's script through
`slots.read_slots`. Nothing was parameterized to move any of them: a tool that needs a repo helper
stays with the helper. `gfx_labelpaint.py` is no longer a stay row - pass 41 quarantined this repo's
copy to `tools/worked_examples/` as dead machinery; game 1's copy still keeps its button FACES table
there.
