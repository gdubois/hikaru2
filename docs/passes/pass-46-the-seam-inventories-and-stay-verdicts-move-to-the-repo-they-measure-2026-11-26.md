## Pass 46 - the seam inventories and stay-verdicts move to the repo they measure (2026-11-26)

### Scope

Candidate 5 of the package-locality review (approved): the per-repo seam inventories and the
hikaru2 stay-verdict prose were held in the shared package README + `seam-hikaru2.tsv`, but only a
game repo can re-measure its own rows (the meter globs the **cwd**'s `tools/*.py` + `tests/*.py`).
This pass moves the hikaru2 half here, full cutover: the package keeps the METER + grammar, the
hikaru rows stay pinned there with a hand-off marker, `coupling.py` itself is untouched.

### The move

- `docs/re/seam.tsv` - this repo's `--tsv` inventory, now regenerated from this repo's root:
  `python3 -X utf8 tools/shared/tools/coupling.py --tsv > docs/re/seam.tsv`. **Pure-move proof:**
  the regenerated rows (header included) are **byte-identical** to the package's last
  `seam-hikaru2.tsv` - `cmp` clean, sha256 `3c81382e4f786926469bbb285d05b66ebdad141f0e1331c1641461c71b7ab397`
  both sides; 147 data rows = 118 tools (19 generic / 63 offset / 24 offset,rom-name / 12 rom-name)
  + 29 tests (17 test-offset / 12 test-generic).
- `docs/re/tool-seam.md` - the verdict file: what the package is (one pointer), the class-grammar
  pointer, the current counts (118 / 19 / 99, 29 tests / 17 shipped-address, 86 of 147 `sys.path`),
  the regeneration command, and the pass-42 per-tool stay verdicts verbatim (moved, not rewritten).
- Package commit `b13d098` (pushed to `origin/main`): deletes `seam-hikaru2.tsv`; the README's
  stay-verdict paragraphs become a two-row pointer table - hikaru2 -> `docs/re/seam.tsv` +
  `docs/re/tool-seam.md`; **hikaru -> `seam-hikaru.tsv` still in the package, handed-off-to: pending
  game-1 session** (that repo is write-forbidden here; its session re-measures into its own tree when
  it bumps the submodule - documented, data not lost meanwhile). This repo takes the pointer bump
  `ad10689 -> b13d098`.

### Pointers updated (live docs only - pass prose is history)

`AGENTS.md` (Probe seam line + Paths bullet: inventory/verdict paths, reasons now `docs/re/tool-seam.md`);
`tools/README.md` (intro + the 99-of-118 / 19-generic / 86-of-147 line, was a stale 100-of-119/75);
`docs/re/README.md` (index row for the two new files); `docs/status.md` (the shared-package bullet).
`docs/passes/pass-42/43/44/45` still name `seam-hikaru2.tsv` - untouched, they record what was true
then, and `git log` in the package holds the file itself.

### Gates

Package pytest 40 passed after the README edit + file delete (pre-commit and post: green); this
repo's `python3 -X utf8 tools/check.py` green; `python3 -X utf8 build.py` reproduces the current
output (sha1 `991a02d3…`); `tools/splitstatus.py --check` rc 0 with this file listed in the Pass log;
new files 644. No tool moved: the counts above are the pre-move numbers, unchanged - the proof of
that is the byte-identical inventory itself.
