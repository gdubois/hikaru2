## Pass 41 - dead game-1 drawing machinery quarantined to worked examples (2026-11-26)

### Scope

Ruling 10 quarantine (Q5a): the confirmed-dead game-1 machinery the seed carried from
`../hikaru/tools/` moved out of the live tool layer into `tools/worked_examples/`,
so `tools/` only holds scripts a game-2 pass can still run. Deadness re-verified per
file by grep (`build.py`, collected tests, `docs/passes/` commands, every live tool)
before each `git mv`.

### Moved (dead, verified one line each)

- `gfx_barwords.py` - referenced only by the README row and the moved siblings' docstrings.
- `gfx_bubbles.py` - README row, moved siblings, and two live references fixed below (`gfx_strippng` default, `gfx_unstage` example).
- `gfx_begpage.py` - README row cites a `patches/gfx_begpage.tsv` that does not exist here (game-1 stage).
- `gfx_matchlabels.py` - README row, `gfx_begpage` docstring (moved too).
- `gfx_panel.py` - README row cites a `patches/gfx_panel.tsv` that does not exist here.
- `gfx_plate.py` - no live reference; only prose "sibling of game 1's gfx_plate.py" in `docs/re/graphics.md`/pass-15, left as history.
- `gfx_labelpaint.py` - `plate_core.py`/pass-37 say its `modal_ink` variant "is dead and was not merged"; pass-26 cites game 1's own copy at `../hikaru/tools/`. Its sweep log `labelpaint_tiles.txt` moved with it.
- `gfx_rankup.py` - README row cites a `patches/gfx_rankup.tsv` that does not exist here.
- `gfx_rankdown.py` - README row cites a `patches/gfx_rankdown.tsv` that does not exist here.

### Live after all - left in `tools/`

- `audit.py`: NOT dead. `tests/test_stage_shape.py` (always runs, no ROM) does
  `from audit import gfx_stages` to parse `build.py`'s `GFX_STAGES` tuple, and
  `tests/test_gfx_hg04plate.py`/`test_gfx_hg05plate.py` import it the same way.
- `text2.py`: live through `audit.py` (module-level `import text2`), and the
  game-1-fixture tests `test_text2`/`test_scriptmap` still call it by path.
- So `tests/test_audit.py`, `test_text2.py`, `test_scriptmap.py`, `test_hgmap.py`
  and `test_gfx_platemap.py` all stay exactly as they are; pytest collection
  (150 passed, 12 skipped) is unchanged by this pass.

### References repointed

- `tools/gfx_strippng.py`: `--painter` default was `gfx_bubbles` - now `required`,
  with `tools/worked_examples/` on `sys.path` so the game-1 painter still resolves.
- `tools/gfx_unstage.py` docstring example: game-1 `gfx_bubbles` stage replaced by
  the live `gfx_menu_bars.tsv` + `gfx_hg05plate.py --pair 0xB736CC` pair.
- `tools/patchdiff.py` docstring example: `@patches/gfx_panel.tsv` -> `@patches/gfx_rankrec_panel.tsv`.
- `tools/README.md`: the nine rows moved to a new "Worked examples" section;
  `AGENTS.md` Paths line re-measured (100 tools, 20 generic, 75 of 150 sys.path)
  and names `tools/worked_examples/`; `.gitignore` gets `!tools/worked_examples/`
  (the template's `tools/*/` ignore would have hidden the folder).
- Moved files' sibling docstring refs dropped their now-wrong `tools/` prefixes.
