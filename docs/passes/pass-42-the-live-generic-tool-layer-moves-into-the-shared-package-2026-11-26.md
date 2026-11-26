## Pass 42 - the live generic tool layer moves into the shared package (2026-11-26)

### Scope

Ruling 12 follow-through (Q6): every LIVE `generic`-classed tool in `tools/` was
triaged against `tools/shared/seam-hikaru2.tsv` (re-measured first) and the stay
verdicts in `tools/shared/README.md`. One tool qualified to move; the rest stay with
their repo-bound helpers - nothing was parameterized.

### Moved (1 tool)

- `plate_core.py` -> `tools/shared/tools/plate_core.py` (submodule commit `aac65ce`, pushed to `origin/main`).
  It bakes no address or ROM name and its only import is the already-shared
  `atlas_codec`; the carrier tables and fonts come in as arguments, so both games
  can use it. `tests/test_plate_core.py` and `test_gfx_nameblob.py` assert game 2's
  shipped addresses, so they stay in this repo's `tests/` - both already put
  `tools/shared/tools` on `sys.path`, so the import follows the existing pattern
  (`sys.path.insert(0, os.path.join(TOOLS, "shared", "tools"))`) with no other change.
  The three live repainters (`gfx_hg04plate`, `gfx_hg05plate`, `gfx_nameblob`)
  already resolve `import plate_core` through their existing shared-dir path insert.

### Stayed, each with a one-line verdict added to its docstring

- Gate tools `check.py check_rom.py textindex.py splitstatus.py skill.py` - this repo's gate (ruling: shared README).
- `rankprobe.py` - game-shaped worked example, ruling 10.
- `atlasmap.py` (drives `mesen_qa.py`), `gfx_labelbands.py` (`gbagfx.py`/`gfx_labels.py`),
  `gfx_pairrender.py` (`hg05.py`), and `layers mgba_shots patchdiff poke ppu_regs
  ramgrab regscan ss_disp` (import this repo's `mgba_run.Session`) - repo-bound helper, stays with it.
- `gfx_blobpaint.py` - generic-classed only because its baked knowledge is game 2's
  `name_entry` route, shot frames and pixel threshold, not an address.
- `g1align.py` - the game-2-overlay vs game-1-script cross-check through `slots.read_slots`.

### Docs and seam

- `tools/shared/seam-hikaru2.tsv` regenerated (`coupling.py --tsv`, 149 rows + header,
  19 live-generic rows left - every one accounted for by the shared-README verdicts);
  shared README "Current state", seam table and verdict paragraph rewritten (package now 26 tools).
- This repo: `tools/README.md` (26-name list, `plate_core` row repointed, coupling counts),
  `AGENTS.md` Paths line (119 tools / 19 generic / 75 of 149), `docs/status.md` standing
  path, and the four `tools/plate_core.py` docstring mentions -> `tools/shared/tools/plate_core.py`.

### Gates run

- `python3 -X utf8 build.py` -> sha1 `991a02d34035e7449d167beb3f4e734c2b1b8871`, 16 stages - identical.
- `python3 -X utf8 tools/qa_shots.py name_entry` -> rc 0, 1/1 baseline rows match, en sha pinned to the build above.
- `tools/check.py` green (150 passed, 12 skipped), `splitstatus.py --check` clean.
