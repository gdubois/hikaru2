## Pass 44 - the shared package doc pass: every tool docstring becomes its interface (2026-11-26)

### Scope

The package (`tools/shared`) held 26 game-agnostic tools whose docstrings were uneven: several named no
call form, most named no error/drift mode, and none said what pins them - an agent cold-reading one had
to open the file body to learn its CLI. This pass makes the docstring the whole interface for all 26
(`mgba_env.py` landed with pass 43's own complete docstring and pins), adds a measured per-tool index to
the package README, and verified the worked examples of the 8 most-consumed tools by running them.
Behavior is unchanged: docstrings and README only, no code edits.

### The package (submodule commit `0e934c2`, pushed to `origin/main`)

- 25 docstrings rewritten: purpose line, exact call/CLI form, input grammars (atlasmap TSV columns,
  sweep2tsv's stdin line shape, vramsum's vramfind-row contract, plate_core's carrier/encode/owner
  callables and which `SystemExit` fires when, gfxpatch's drift rule), output shapes, "does it need
  PIL/numpy/an emulator dump", and the pin - test file name or an explicit `untested`.
- Rotted examples found and fixed (the findings): `coupling.py` documented its pre-extraction path
  (`tools/coupling.py`), `romdiff.py` claimed exit 2 on bad input (it exits 1), `gfxpatch.py` said the
  `old` column is "skipped-but-verified" - drift actually fails the whole run before any write,
  `tilefind.py` described an output shape it never prints, `hg03_sheet.py` said type 3 is skipped (only a
  TYPE filter skips it). The 8 worked examples (atlas_codec gfx_font plate_core gfxpatch hg03 coupling
  vramsum bps) were run under /tmp or the repo and pass.
- Untested tools are flagged in both the docstring and the index: `atlasgrid band blobs blockcopy
  boardcells box clean coupling dotfind gfx_inklines glyphhunt grid hg03 hg03_sheet ramdiff romdiff
  routetl tilefind vramsum` - no test crosses their interface (`romdiff` has only its built-in
  `--selftest`). Adding package-local tests for the pinned-but-not-package-tested `bps`/`hg03`/`romdiff`
  is a separate candidate, flagged not done.
- README: a 26-row index (job · consumers today · pinned by, every count from grep of imports/CLI
  references, not memory) replaces the flat tool list; the split-rule, contract, stay-verdict and
  known-bug sections stand.

### Seam refresh

`seam-hikaru2.tsv` re-measured from this repo's root: byte-identical to pass 43's (118 tools / 19
generic / 99 bound / 29 tests / 17 test-offset / 86 of 147 `sys.path`). `seam-hikaru.tsv` re-measured
**read-only** from `../hikaru` (the package's `coupling.py` run against that tree; the only write was
this package's TSV): 104 / 17 / 87 / 32 / 13 / 86 of 136 - unchanged. The README seam table and the
stay-verdict now agree with both files.

### Gates

Package suite `python3 -m pytest tools/tests`: 18 passed (includes pass 43's 9). `python3 -X utf8
tools/check.py`: 152 passed, 12 skipped. `tools/splitstatus.py --check`: 0. `python3 -X utf8 build.py`
reproduces `991a02d3…` (doc-only, the hard gate). Submodule pointer bumped to `0e934c2` here.
