## Pass 43 - the boot seam and the poke grammar move into the shared package: `mgba_boot` is gone (2026-11-26)

### Scope

Pass 40 folded 13 boot preambles and 6 poke copies into this repo's `tools/mgba_boot.py`, and left
`tools/shared/tools/mgba_env.py` (24 lines, the import-for-side-effect LD_PRELOAD fix from the extraction
pass) unreferenced here with a note to delete-or-adopt it later. This is the adoption: the package module
becomes the seam, backward-compatibly, and `tools/mgba_boot.py` is deleted. No CLI or behavior change -
`parse_pokes` and `poke` are lifted verbatim - and `../hikaru` gets zero edits.

### The package (submodule commit `d64556a`, pushed to `origin/main`)

- `ensure_env()` - the pass-40 boot: the vendored `tools/mgba-build/python/lib.*`, the game repo's `tools/`
  and the package's `tools/` onto `sys.path`, then the LD_PRELOAD re-exec. The marker is unchanged
  (`LD_PRELOAD` containing `mgba-shim.so`), so the boot is idempotent and external `LD_PRELOAD=…`
  invocations (`AGENTS.md`, `qa_shots`' subprocess rows) still never re-exec.
- `parse_pokes(specs)` / `poke(core, addr, val, width=4)` - pass 40's grammar and EWRAM/IWRAM writer.
- The boot still runs at **import time**, guarded only by that marker: game 1's 11 bare
  `import mgba_env  # noqa: F401,E402` lines are the whole preamble and must keep working when that repo
  bumps its pin. A consumer that calls `ensure_env()` again gets a no-op.
- Finding the vendored build changed once, on purpose: two levels up from the package's own layout
  (`<repo>/tools/shared/tools` -> `<repo>/tools`), with **cwd** as the fallback. The old cwd-only walk broke
  a probe started from another directory; a `__file__`-only walk searches inside the package and silently
  skips the preload (the bug the extraction pass documented). Standalone (the package without a game repo)
  finds neither, so the boot is a no-op there instead of a silent miss.
- `tools/tests/test_mgba_env.py` - the 7 grammar/marker tests moved from `tests/test_mgba_boot.py`, plus the
  import-time boot and an idempotence test (a second `ensure_env()` with the marker set must not re-exec):
  9 tests. The test file sets the marker before importing the module, so importing it never re-execs the
  test runner.

### Repo side

- 13 runners repointed - `mgba_run ramwp dmawp mgba_bp pcbreak mgba_snap hg03_trace rambp ramwatch
  rankprobe vram_trace vram_watch vramtilewatch`: `import mgba_boot` + `mgba_boot.ensure_env()` becomes the
  repo's existing shared-path line (`sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools"))`)
  plus `import mgba_env` / `from mgba_env import parse_pokes, poke`, i.e. game 1's shape. `qa_tour` and
  `scenewalk` repoint `parse_pokes` only - their boot comes through the `mgba_run` import they already have.
  `Session.poke32` stays a thin wrapper over the package's `poke`.
- Deleted: `tools/mgba_boot.py`, `tests/test_mgba_boot.py`.
- Docs: `tools/README.md` harness header + seam row repointed to `tools/shared/tools/mgba_env.py`;
  `docs/coding-standards.md` "imports the bindings" bullet; `docs/skill-gotchas.md`'s poke-seam reference;
  `AGENTS.md` seam counts. `tools/shared/README.md` gains "The boot seam" (the three functions, the compat
  import-time side effect, consumers per repo) and its `mgba_env` path rule is rewritten.
- `tools/shared/seam-hikaru2.tsv` re-measured with `coupling.py --tsv`: 118 tools / 19 generic / 99
  game-bound, 29 tests of which 17 assert shipped addresses, **86 of 147** files juggle `sys.path`. Delta: the
  `tools/mgba_boot.py` (`offset`) and `tests/test_mgba_boot.py` (`test-offset`) rows are gone, and 13 consumers
  gained a path line (75 -> 86).

### hikaru (read-only proof, no edits, no commit)

`git -C ../hikaru ls-tree HEAD tools/shared` before and after this commit: `66bacaa599e0…` - the pre-move
copy of `mgba_env.py`. Its 11 consumers (`hg03_trace mgba_run mgba_snap pcbreak rambp ramwatch ramwp
rankprobe vram_trace vram_watch vramtilewatch`) are byte-unchanged and keep importing their pinned shim, so
this pass cannot break them; game 1 picks up the full seam whenever its own session bumps the submodule.

### Gates run

- Submodule suite: `python3 -X utf8 -m pytest -q tools/tests` -> 18 passed (9 of them the seam file). The
  same suite with the package checked out outside a game repo: 17 passed, 1 skipped (no vendored build to
  re-exec with), and no re-exec loop.
- `python3 -X utf8 tools/check.py` -> 152 passed, 12 skipped (was 150/12: -7 `mgba_boot`, +9 `mgba_env`),
  collected by the existing `pytest.ini` `testpaths` line - no new mechanism.
- Pass-40's cheap probe set, run with no `LD_PRELOAD` in the environment so every row goes through the
  seam's re-exec against `991a02d3`: `mgba_run` 0, `ramwp` 0 (it printed `poke 0202A9A8 = 00000006 at f=800`
  and 2 write hits, so the grammar still lands), `dmawp` 0, `pcbreak` 0, `mgba_snap` 0, `hg03_trace` 0,
  `scenewalk` 0, `vramtilewatch` 0, `qa_tour --only menu_warp` 0 (warp shot lands), `qa_shots name_entry` 0
  with the baseline row matching. `dmawp`/`pcbreak` report "no change / no hit in N steps" at their cheap
  arguments - that row proves the boot, not the find. `mgba_bp` rc=134: the pre-existing silent
  `setBreakpoint` SIGABRT of this vendored libmgba, recorded in `docs/skill-gotchas.md`.
- `python3 -X utf8 build.py` -> sha1 `991a02d34035e7449d167beb3f4e734c2b1b8871`, 16 gfx stages - identical.
