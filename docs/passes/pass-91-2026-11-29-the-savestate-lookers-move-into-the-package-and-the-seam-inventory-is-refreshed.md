## pass 91 (2026-11-29) - the savestate lookers move into the package and the seam inventory is refreshed

Two jobs, both standing todo items: promote the duplicated savestate render/inspect path
(todo #4), and re-triage the seam inventory (the last `coupling.py` run was pass 46's, 13 passes
and ~30 tools ago).

### What moved

`tools/ss_disp.py`, `tools/ss_obj.py`, `tools/mgba_state.py` were **byte-identical in this repo and
game 1** (`diff -q` silent) and bake no game address - only GBA hardware IO offsets. They now live in
the shared package as four files (one commit, `e6a390d` on `origin/main`):

- `tools/shared/tools/ss_warp.py` - the runner all three share: boot the ROM, load a state (raw, or a
  mGBA >= 0.11 GUI quick save unwrapped in memory through `ss_png2raw.state_of`), run frames from a
  `mgba_env.plan_of` route or idle, return `Frame(number, image, memory, core)`; plus `save_state`,
  `region_bytes` (whole region - the palette-truncation fix the package README lists under "Known
  bugs") and `region_bytes_full` for `vramfull`.
- `tools/shared/tools/ss_disp.py ROM STATE [--frame]`, `ss_obj.py ROM STATE [--frame --box --rom-pool]`,
  `ss_save.py ROM --route --shot --out` (the old `mgba_state.py`).
- `tools/shared/tools/tests/test_ss_{warp,disp,obj,save}.py` - state unwrap, whole-region reads, raw
  state save, the IO offset table + u16 decode + fixed-width report form, objmap argv/region order,
  the reload verdict and its exit code.

`mgba_env` and the mGBA bindings are imported inside `main()` (the `atlasmap.py`/`zerowindow.py`
shape), so `--help` and the pins boot nothing. `ss_obj` still calls the **game repo's** `objmap.py`,
resolved from `mgba_env.TOOLS` - `objmap.py` is not promoted, both repos keep it.

Deleted here: `tools/mgba_state.py`, `tools/ss_disp.py`, `tools/ss_obj.py`. `tests/test_mgba_state.py`
stays - despite the name it pins `mgba_run.py --save-state/--state`, the boot seam, not the promoted
CLI.

### Proof (run by the worker, not just pins)

- `pytest -q tools/shared/tools/tests` from this repo: 100 passed, 1 skipped; same from the package
  root; `tests/test_shared_scripts.py` green; each new test file exits 0 as a bare script; `--help`
  works for all three CLIs.
- Live equivalence on this repo's build ROM at `boot.txt` f200: `ss_save` wrote a state
  **byte-identical** to `tools/mgba_state.py`'s (397,312 B), `ss_disp` printed the same 19 rows,
  `ss_obj` wrote byte-identical `vramfull`/`oam`/`palette`/shot dumps and identical objmap rows.
- Game 1 mirrors the deletion; its gitlink now also points at `e6a390d` (it was 2 commits behind).

### Seam re-measured (the inventory was stale)

`coupling.py --tsv > docs/re/seam.tsv` regenerated: it had been missing pass 60-90 tools
(`blscan compliance gfx_cardview gfx_matchpill gfx_pixeltile gfx_scratch gfx_shotfind gfx_tilefind
gfx_windowattrib hg4bpp_* jp_backlog jptriage jptwin kanahunt ptrscan screen_* textgap` and their
tests). New counts: **140 tools / 27 generic-classed / 113 game-bound; 43 tests, 28 asserting shipped
addresses; 109 of 183 files juggle `sys.path` to reach `tools/`** (`tools/dmawatch.py`, still
untracked in the CardFrame990138 slice, is deliberately not in the inventory yet).

`docs/re/tool-seam.md` now carries a stay verdict for every generic-classed row. New verdicts the
pass-42 text didn't cover:

- `dmawp.py freespace.py gbagfx.py ramwp.py tbl.py` are **shims** - the implementation is already in
  the package, the repo file is a ten-line forwarder for `tools/<name>.py` call sites and
  `import <name>`.
- `compliance.py` / `textgap.py` import this repo's `slots`; `screen_overlay.py` draws
  `screen_attribute.py`'s boxes; `hg4bpp_sheets.py` walks every `patches/gfx_*.tsv` stage run and
  `hg4bpp_screen_verdicts.py` reads `work/hgscan2/groups.tsv` - generic code over repo table
  conventions.
- `atlasmap.py` left the generic set (it names a ROM); `ss_disp.py` left it by moving.

Nothing was promoted that needs a repo helper, and nothing was parameterized to force a move.

### Not checked

- Neither repo has a live `ss_*` shot after the cut: game 1's migration is its pass 78 (deletion +
  README/AGENTS/status paths), proven only by the pins and game 2's byte-identical equivalence run.
- A warp of a **stale** state against a rebuilt ROM prints garbage registers instead of failing -
  mGBA accepts it. Callers must regenerate states after any ROM change (the repo docs already say
  this).
- The package README's tool-count line was already stale by 5 before this commit; left alone.
