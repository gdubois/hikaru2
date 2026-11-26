## Pass 45 - one HG-header predicate, measured on both dumps; the untested tools get package tests (2026-11-26)

### Scope

Three tools in the package each carried their own scan for the same `HG` header grammar -
`hg03.containers`, `blobs.blobs`, `hg03_sheet.main` - with filters that had drifted apart, and three
more (`bps`, `hg03`, `romdiff`) were the load-bearing but untested ones (pass 44 flagged them, did
not touch them). This pass unifies the scan *only after measuring what each filter actually accepts
on both dumps*, writes the package-local pytest for those three, and replaces `glyphhunt.py`'s
hand-rolled PNG decoder with PIL like its shot-tool siblings. No game-repo caller changed: the
package commits are `b957f31` (predicate + tests) and `ad10689` (glyphhunt), both pushed to
`origin/main`; this repo takes the pointer bump and nothing else.

### The predicate comparison (measured before unifying, both dumps)

Type-03 headers, `Hikaru no Go 2 (Japan).gba` / `../hikaru`'s `Hikaru no Go (Japan) (Rev 1).gba`:

| scan | filters it applied | game 2 | game 1 |
|---|---|---|---|
| raw `HG\x03\x00` magic hits | none | 590 | 273 |
| `hg03.containers` | zero tail, w/h non-zero, **no bounds** | 285 | 272 |
| `blobs` | 1<=w<=512, **1<=h<=64**, tail NOT checked | 264 | 187 |
| `hg03_sheet` (type 3) | types 0-15, 2<=w<=240, **2<=h<=80**, zero tail, payload fits | 265 | 192 |
| `hg03_sheet` (all types) | same, no TYPE filter | 541 | 417 |

The disagreement is real and it is the **height ceiling**: 21 / 85 of the well-formed type-03
containers have h > 64 (up to 192 / 224) and every one of them sits inside its ROM, so `blobs`'s
`h<=64` drops them while `hg03` and `hg03_sheet` keep them; 1 / 5 of those have h in 65..80 and are
therefore visible in the contact sheet but invisible to `blobs` (game 2: `0x992EA8` 64x80; game 1:
`0x2ACC20` 144x80 and four 112x80 rows at `0x2ADB80 / 0x2ADC30 / 0x2ADCE0 / 0x2ADD90`). Nothing else
disagrees on these dumps: the zero-tail test is a no-op (0 dirty tails among the 590 / 273 magic
hits) and every `w` bound is a no-op (max w = 240). So the unified predicate is one function with the
filters **as arguments**, and each tool passes the arguments it has always had - the alternative
(one averaged default) would have moved `docs/re/graphics.md`'s published 264-blob row and the
`hg03.py list` counts every pass log quotes. Consumers stay compatible by construction:
`containers(rom, type_)` keeps its signature, so `hgmap.py` / `hg03_trace.py` (both repos) needed
no edit - the only two callers of the library form.

Decision recorded, not averaged: a shared default that dropped `blobs`' h<=64 would have added 21 /
85 ramps whose payload the game never DMA-copies as one palette group (h up to 192 spans several
0x20-aligned groups), and one that adopted `hg03_sheet`'s 2<=w<=240 would have hidden 240-wide ramps
from `blobs`. The header grammar is shared; the *question each tool asks* decides the bounds.

Also measured, for the record: after `hg03_sheet`'s filter only types 01 and 03 survive in either
dump (541 = 276+265, 417 = 225+192), although raw magic hits also land on types 0, 4, 5, 6 (1333 of
them type 5 in game 2) - the tail+bounds test is what rejects that noise. And the collection-panel
find of pass 35 was **not** a `blobs`-style scan: it was a stride-`0x80` zero-sweep of HG01/HG04
headers over the panel region (`docs/passes/pass-35-*`, the HG01 map `0xEC6E20` + HG04 atlas
`0xEC6FD0`), repo-side and still repo-side; nothing in either game repo calls `blobs` today except
the AGENTS probe line.

### The package (submodule `ad10689`, pushed to `origin/main`)

- `hg03.py`: new `scan(rom, types=(3,), wlim=(1, None), hlim=(1, None), tail=True)` - one header
  predicate, every filter an argument; `containers()` is now `scan(rom, (type_,))`. The module
  docstring carries the table above so nobody re-derives it or merges the filters.
- `blobs.py`: `blobs()` = `scan(rom, (3,), (1, 512), (1, 64), tail=False)`; its own regex/`struct`
  loop is gone. `hg03_sheet.py`: `scan(rom, range(16) if typ is None else (typ,), (2, 240), (2, 80))`;
  the in-ROM payload test stays there because it is a render constraint (4bpp stride), not a header
  one. `hg03_sheet`'s unused `math` import went with them.
- Behavior proof, old copy from `git` vs new, same arguments, both dumps: `hg03.py list` output
  byte-identical (285 / 272 rows; type 1: 276 / 227), `blobs.py` output byte-identical (the
  "# …: 264 HG03 blobs, 4 live" and "187 …, 0 live" count lines plus every row), `hg03_sheet.py`
  listings identical and its output PNG **byte-identical** (541 / 417 containers; the 80-container
  `3 0xE00000 0xF00000` type-3 window too). Pre-existing quirks kept as they were: an empty cell
  list still dies in `sheet.save`, and `argv[3]` must be a number when the offset window is used.
- `glyphhunt.py` (`ad10689`): `read_png` (38 lines: chunk walk, `zlib`, four scanline filter types)
  deleted, `PIL.Image.open` + a mode assert instead, like `band boardcells box dotfind gfx_inklines
  grid hg03_sheet`. Proof: whole stdout byte-identical old vs new on real mGBA shots -
  `work/qa/shots/collection_jp.png` 335 component rows, `collection_en` 228,
  `survival_course_jp` 507, `freeplay_game_jp` 49, `freeplay_game_en` 16, `name_entry_jp` /
  `rankrec_jp` (0 bright pixels) - identical again under `--x0/--y0/--x1/--y1/--thr` variants and on
  an RGBA copy of a real shot; grayscale, palette-P and 16-bit PNGs still fail with the same
  `AssertionError: need 8-bit RGB/RGBA PNG`.

### Tests (package suite 18 -> 40)

- `tools/tests/test_hg03.py` (8): fabricated headers, one edge per row - zero w, zero h, dirty tail,
  foreign type, `h=65/81`, `w=1/513`, type `0x1F` - asserted against `containers`, `scan` with each
  consumer's argument set, and `blobs()` (so a drift in `blobs`' bounds fails a test, not a pass
  log); `decode` reads its payload and refuses a non-container; plus `test_real_rom_smoke`, which
  runs against the consuming repo's own `rom/*.gba` (filter hierarchy holds, first container
  decodes) and skips in a clone with no ROM - no game address appears in the package.
- `tools/tests/test_bps.py` (7): make/apply round-trip on a fabricated 4 KiB ROM (rewritten label,
  a 100-byte zero run for TargetCopy, a grown tail), the CRC chain pinned by field (source / target
  / patch trailer), the shrinking case, the wrong-base refusal (`source checksum mismatch`) - a
  wrong ROM and an off-by-one length - a corrupt patch, a payload tamper whose trailer was repaired
  (so only the target CRC can catch it), the CLI `make`'s own re-verify then `apply`, and
  `bps.py --selftest` under subprocess.
- `tools/tests/test_romdiff.py` (7): `--selftest` exit 0 through the CLI, an allowed range exits 0,
  a stray byte exits 1 and prints `0x00000A: orig=0A new=99`, a write log that covers its bytes
  exits 0, a write-log drift exits 1 (`text wrote aac0, NEW has aabb`), a short NEW exits 1, and a
  usage error prints the docstring on stderr with exit 1 - the corrected docstring's contract, now
  pinned.

Docstring flags flipped for `bps`, `hg03`, `romdiff` (and `hg03_sheet`'s render path named
explicitly), and the package README's index column + "untested candidates" paragraph follow.

### Seam refresh

Re-measured `coupling.py --tsv` from both repo roots after the new test files: `seam-hikaru2.tsv`
and `seam-hikaru.tsv` are **byte-identical to pass 44's** (0 diff lines) - the tool globs a game
repo's `tools/*.py` and `tests/*.py`, and every file this pass added lives inside the package, so no
row changes and neither TSV was rewritten.

### Gates

Package `python3 -m pytest`: 40 passed (18 before). `python3 -X utf8 tools/check.py`: 152 passed,
12 skipped. `tools/splitstatus.py --check`: 0. `python3 -X utf8 build.py` reproduces
`991a02d3…` (no patched-byte path was touched - the HG scans are read-only, `glyphhunt` is
diagnosis-only). Submodule pointer bumped to `ad10689` here.
