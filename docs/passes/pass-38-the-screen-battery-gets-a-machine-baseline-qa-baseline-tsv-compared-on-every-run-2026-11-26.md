## Pass 38 - the screen battery gets a machine baseline: qa_baseline.tsv, compared on every run (2026-11-26)

### Scope

`qa_shots.py` used to print per-screen `DIFF n px` and compare against nothing; the
expected counts lived only in pass-doc prose, so a regression showed up as a number
nobody checked. The battery now carries a committed machine baseline,
`tools/qa_baseline.tsv`: one row per tour screen with `screen  frame  diff_px  x0 x1 y0 y1`
(the diff-pixel count plus the inclusive bbox around the changed pixels, the form the
pass prose already used, e.g. pass 35's `1,482 px at x[143,216] y[24,76]`). Every run
compares all rows against it: any mismatch prints one `BASELINE ... -> RUN ...` line per
changed row (plus NEW/MISSING for screen-list changes) and exits 1. A named-subset run
(`qa_shots.py options`) compares only the subset's rows, so spot-checks don't report the
unshot screens as missing. `--update-baseline` re-measures the full tour, rewrites the
whole baseline. The SIGBUS guards (ROM sha1 mid-run check + the build sidecar check) are
untouched and still gate every exit.

### Shape

The per-row machinery moved into importable functions so the logic is testable without
emulators: `diff_stats(a, b)` (numpy diff count + bbox), `load_baseline` /
`save_baseline` (TSV with a pinned header and per-row column-count assert), `fmt` (the
`DIFF n px x[..] y[..]` / `SAME` line) and `compare(rows, base)` (the diff summary).
qa_shots' module import no longer pulls `qa_tour` - and with it the mgba runtime and the
shim re-exec - `tour` is imported inside `main()` instead; `import qa_shots` is now just
numpy + PIL. New `tests/test_qa_baseline.py` pins the TSV roundtrip, header/short-row
rejection, compare (count flip, bbox flip, frame change, SAME->DIFF, NEW, MISSING) and
`diff_stats` on synthetic rows and two 4x4 images.

### Baseline seeded

Seeded from a full battery run on the current build image (sha1 `991a02d3...`, sidecar
match, no rebuild during the run): 22 rows, the green rows of the pass-37 state. The
nonzero rows are exactly the painted surfaces the pass docs describe; the rest are SAME.
Deliberate-failure check: flipping one baseline number and re-running that screen makes
`qa_shots.py` print the `BASELINE ... -> RUN ...` line and exit 1; flipping it back
exits 0.
