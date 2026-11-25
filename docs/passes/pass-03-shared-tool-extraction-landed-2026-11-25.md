## Pass 03 - shared tool extraction landed (2026-11-25)

Ruling 12's extraction pass: the game-agnostic half of `tools/` now lives in the submodule
`tools/shared`, one copy serving both games, called as `tools/shared/tools/<name>.py ROM ...`.

**Moved (25):** `atlas_codec atlasgrid band blobs blockcopy boardcells box bps clean dotfind gfx_font
gfx_inklines gfxpatch glyphhunt grid hg03 hg03_sheet mgba_env ramdiff romdiff routetl ss_png2raw
sweep2tsv tilefind vramsum`. Every one of these was byte-identical in `../hikaru` and here (`cmp` over all
of them), so there was nothing to reconcile; `vramsum.py` existed only in this repo and now serves both.
Their docstring usage lines name the new path. Two of them needed a path fix, not a copy: `mgba_env.py`
now finds the vendored `mgba-shim.so` in the *calling* repo's `tools/mgba-build` (its old `__file__`-relative
lookup would have looked inside the submodule and silently skipped the preload), and `clean.py` takes the
project from the cwd instead of a `__file__` parent.

**Stayed (the 17 generic-classed rows the filter does not clear), each with the reason:** the gate tools
`check.py`, `check_rom.py`, `textindex.py`, `splitstatus.py`, `skill.py` - one repo's `rom.sha1`, test
suite, `text-index.tsv` and pass log each; `rankprobe.py` - game 1's rank-banner shape as a worked example
(ruling 10); and the tools whose helper is repo-bound: `atlasmap.py` drives `mesen_qa.py` (bakes the built
ROM name), `gfx_labelbands.py` imports `gbagfx.py` + `gfx_labels.py`, `gfx_labelpaint.py` bakes the button
FACES screen table, and `layers / mgba_shots / patchdiff / poke / ppu_regs / ramgrab / regscan / ss_disp`
import this repo's `mgba_run.Session`. `tools/shared/README.md` carries the same list.

**Callers updated:** 31 files gained `sys.path.insert(0, os.path.join(TOOLS, "shared", "tools"))` or the
`__file__`-relative equivalent (26 tools, 5 tests); `tools/audit.py`'s `bps.py` subprocess and the untracked
`tools/hgbank.py` name the new path too. `AGENTS.md`, `tools/README.md`, `docs/coding-standards.md`,
`docs/skill-gotchas.md`, `docs/re/graphics.md` and `docs/re/method.md` name the new paths, as do the lettering
tools' own usage lines (`gfx_font`, `bps`, `atlas_codec`, `ramdiff`), and `pytest.ini` collects
`tools/shared/tools/tests`.
`tests/test_gfx_font.py` and `tests/test_ss_png2raw.py` moved with their tool; `tests/test_gfxpatch.py`
stayed because it gates this repo's `patches/gfx_*.tsv` and the `build.py` stage wiring; every
`test-offset` row stayed and now imports the tool from the shared dir.

**Measured after the cut** (`python3 -X utf8 tools/shared/tools/coupling.py`): 109 tools, 17 generic, 19
tests of which 10 assert shipped addresses, 74 of 128 files juggle `sys.path`. Inventories regenerated:
`tools/shared/seam-hikaru2.tsv` (and `seam-hikaru.tsv` from the other repo). `python3 -X utf8
tools/check.py` after the cut: **57 passed, 12 skipped** - the 12 still fixture game 1's dump; the suite grew
past the pre-cut 52 through other passes' tests, not this one.
