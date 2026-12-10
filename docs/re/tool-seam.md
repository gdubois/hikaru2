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
- Current counts (2026-12-10, re-measured after pass 111: pillcapsules moved out, gfx_unstage
  shimmed in - game 1's push promoted it):
  **142 tools / 28 generic-classed / 114 game-bound; 44 tests, 30 of them asserting shipped
  addresses (those stay with the game); 110 of 186 files juggle `sys.path` to reach `tools/`.**

**`generic` is a filter, not a verdict - here is the verdict (pass 42, refreshed passes 91 and 111).** Moved:
the tools in the `tools/shared/README.md` index (`hg03.py` and `hg03_sheet.py` included:
container-format parsers, ROM already an argument, nothing baked; `plate_core.py` joined in pass 42;
`mgba_env.py` seeded at extraction and grew the boot seam in pass 43; `ss_warp.py`, `ss_save.py`,
`ss_disp.py` and `ss_obj.py` joined in pass 91 - those three lookers were byte-identical copies in
this repo and game 1, they bake no address (only GBA IO offsets), and `ss_obj` reaches the *repo's*
`objmap.py` through `mgba_env.TOOLS`. Pass 91 deleted this repo's `mgba_state.py`, `ss_disp.py` and
`ss_obj.py`; the savestate round-trip pin stays here as `tests/test_mgba_state.py`, which tests
`mgba_run.py --save-state/--state`, not the promoted CLI.
`pillcapsules.py` joined in pass 111 (rule-16 capsule interiors measured off a shot's modal face
colour; the box table it rewrites and the shot evidence stay here). The same pass's submodule bump
pulled in game 1's promotion of `gfx_unstage` (`5524538`): this repo's seeded copy became the
ten-line shim (the `dmawp.py` pattern below), and the package's `test_gfx_unstage.py` -
byte-identical to this repo's former `tests/test_gfx_unstage.py` - now pins the logic, so the
duplicate test was deleted. The generic set is the 28 rows below, zero untriaged.

The 28 generic-classed rows that stay in this repo, each saying so in its own docstring or here:

- the gate tools `check.py check_rom.py textindex.py splitstatus.py skill.py` (one pinned
  `rom.sha1`, one `text-index.tsv`, one pass log, one vendored skill folder);
- the six shims `dmawp.py freespace.py gbagfx.py gfx_unstage.py ramwp.py tbl.py` - the
  implementation already lives in the package, this repo's file is the ten-line forwarder that
  keeps `tools/<name>.py` call sites and `import <name>` working;
- `rankprobe.py` (game 1's rank-banner tables are its worked example - a method for game 2, not
  shared tooling, ruling 10);
- the tools whose helper is repo-bound, the binding visible in the line that imports it -
  `compliance.py` and `textgap.py` import this repo's `slots`, `gfx_labelbands.py` imports
  `gbagfx.py`/`gfx_labels.py`, `gfx_pairrender.py` imports this repo's `hg05.py`,
  `screen_overlay.py` draws `screen_attribute.py`'s boxes, and `layers mgba_shots patchdiff poke
  ppu_regs ramgrab regscan` import this repo's `mgba_run.Session`;
- `hg4bpp_sheets.py` intersects each record's payload spans with every `patches/gfx_*.tsv` stage
  run, and `hg4bpp_screen_verdicts.py` reads `work/hgscan2/groups.tsv` - generic code over this
  repo's table conventions;
- two that pass the filter only because their baked knowledge is a route and a grammar, not an
  address - `gfx_blobpaint.py` bakes this repo's `name_entry` route, shot frames and pixel
  threshold, and `g1align.py` cross-checks this repo's EN overlay against game 1's script through
  `slots.read_slots`.

Nothing was parameterized to move any of them: a tool that needs a repo helper stays with the
helper. Two rows left the generic set with this refresh: `atlasmap.py` names a ROM (and drives
`mesen_qa.py`), and `ss_disp.py` is now in the package. `gfx_labelpaint.py` is not a stay row - pass
41 quarantined this repo's copy to `tools/worked_examples/` as dead machinery; game 1's copy still
keeps its button FACES table there.
