## Pass 40 - the emulator boot dance and the poke grammar fold into one seam: `mgba_boot` (2026-11-26)

### Scope

Refactor only - no CLI or behavior change for any documented invocation, no new probe. The mGBA
boot preamble (put the vendored `mgba-build/python/lib.*` on `sys.path`, import the shim loader,
import the bindings, silence the log) was hand-pasted in 13 runners, and the `--poke` write was
reimplemented six times. All of it now lives in `tools/mgba_boot.py`:

- `ensure_env()` - the sys.path setup plus the LD_PRELOAD re-exec dance that lived inside
  `tools/shared/tools/mgba_env.py` as an import side effect, and the explanatory comment about the
  eReader stubs that was re-pasted next to every `import mgba_env`. Consumers' heads collapse to
  `import mgba_boot; mgba_boot.ensure_env()` above their first `capstone`/`mgba` import.
- `parse_pokes(specs)` - one `"FRAME:ADDR:VAL[:WIDTH]"` parser (base-0 ints, val masked to 32 bits,
  WIDTH default 4), the grammar `mgba_run --poke` always had plus the optional width
  `ramwp`/`mgba_bp`/`vramtilewatch` document.
- `poke(core, addr, val, width=4)` and `Session.poke32` - the u32/u16/u8 little-endian writer.

Converted runners (13 preambles deleted): `mgba_run` (internal poke copy replaced too), `ramwp`,
`dmawp` (its inline 3-field parse copy too), `mgba_bp`, `pcbreak`, `mgba_snap`, `hg03_trace`,
`rambp`, `ramwatch`, `rankprobe`, `vram_trace`, `vram_watch`, `vramtilewatch`. Poke copies deleted
(6): `qa_tour.poke32`, `scenewalk.poke32` (byte-identical pair), `mgba_bp.poke`, `ramwp.poke`,
`vramtilewatch.poke`, `mgba_run`'s inline write. `qa_tour`/`scenewalk` now call `Session.poke32`
and `parse_pokes`; their boot was already the seam's, via the `mgba_run` import. `qa_shots` keeps
its per-row subprocess boot (crash isolation - now commented) and the explicit `LD_PRELOAD=` in
that child env: the seam's marker is exactly that `LD_PRELOAD` contains `mgba-shim.so`, so
external invocations (`AGENTS.md`, route headers, `qa_shots`) never re-exec and keep working.

### What the 13 preambles actually differed in

The explanatory comment (`(re-execs with mgba-shim.so preloaded; must precede the bindings)`) was
verbatim in 12 of 13; `dmawp.py`'s `import mgba_env` carried no comment at all. Ordering differed:
`hg03_trace`/`vram_trace`/`vram_watch` imported `capstone` up in the stdlib group (before the
re-exec), `rankprobe`/`mgba_snap` inserted `TOOLS` first and the shared dir in a different order,
`ramwp`/`dmawp`/`mgba_bp`/`pcbreak`/`rambp` imported `capstone` between the path inserts and the
loader, `mgba_snap` omitted the `sys.path.insert(0, TOOLS)` after silence, `vramtilewatch` had no
`_log.silence()` at all. All six shapes collapse to one `ensure_env()` call.

### Where the six poke copies differed (unification notes)

- `qa_tour.poke32` / `scenewalk.poke32`: byte-identical; became `Session.poke32`.
- `mgba_run`'s write range-checked EWRAM/IWRAM via `ram_region()` and **silently skipped** an
  out-of-range address; the seam raises instead. Nothing in the repo pokes outside RAM (every
  documented spec is `0x0202A9A8`-band EWRAM).
- `ramwp.poke` poked through a SEG list that also covered **VRAM and SRAM** windows; the seam is
  EWRAM/IWRAM only (what its help text and `vramtilewatch`'s already promise). Its `--dump` keeps
  the full SEG list. No repo usage pokes VRAM/SRAM.
- `vramtilewatch.poke` masked offsets (`& 0x1FFFF` / `& 0xFFFF`) instead of subtracting the base,
  so an EWRAM poke at `>= 0x02020000` (e.g. the warp's `0x0202A9A8`) wrapped to the wrong byte -
  latent bug, fixed by the seam. Recorded in `docs/skill-gotchas.md`.
- Width writes (`uN[off // N]`) became byte loops - equal for the aligned addresses all tools use.
- Negative fields (`int(x, 0)` accepted them; a negative frame silently no-op'd, a negative addr
  was nonsense) now raise `ValueError`.

`tools/shared/tools/mgba_env.py` (submodule) is now unreferenced by repo tools but left in place:
it lives in the `gba-re-tools` submodule, whose commit+push is a separate decision, and the
session-scratch `work/` scripts still import it. Delete it there once no consumer remains.

### Verification

- `pytest`: 150 passed, 12 skipped (new `tests/test_mgba_boot.py`: grammar - hex/dec/width/mask,
  wrong field count and negatives raise - and the marker: re-exec once when `LD_PRELOAD` lacks
  the shim, no-op on the second pass / external `LD_PRELOAD=`).
- Every converted probe smoke-run once against the current build (`991a02d3`), no `LD_PRELOAD`
  set, so each ran through the seam's re-exec: mgba_run/ramwp/dmawp/pcbreak/mgba_snap/hg03_trace/
  scenewalk/vramtilewatch/rambp/ramwatch/rankprobe/vram_trace/vram_watch rc=0;
  `qa_tour --only menu_warp` rc=0 (shot proves the warp poke still lands);
  `qa_shots name_entry` rc=0, baseline row matches. `mgba_bp` rc=134 both after the change **and
  with the HEAD version**: this vendored libmgba SIGABRTs (silently) as soon as
  `setBreakpoint` is called on the bare custom debugger - pre-existing, unrelated to the seam,
  recorded in `docs/skill-gotchas.md`.
- `python3 -X utf8 build.py` reproduces the unchanged build sha `991a02d3...`.
