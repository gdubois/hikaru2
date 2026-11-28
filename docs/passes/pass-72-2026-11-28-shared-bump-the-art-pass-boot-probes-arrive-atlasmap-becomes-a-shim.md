## Pass 72 (2026-11-28): shared bump - the art-pass boot probes arrive, atlasmap becomes a shim

### Scope
Game 1's pass 73 moved the tile-attribution probes into `tools/shared`; this repo takes
the same tools (gitlink `1af42c2` -> `3ba6200`, pushed to `origin/main`).

### Done
- `tools/atlasmap.py` is now a thin wrapper over the package's boot-probe map (mGBA
  seam, ~2 s/boot, binary half-search; `--route` required, `--png` accepted as a
  no-op). The old Mesen sweep copy is gone. `atlasgrid` stays the origin resolver.
- `gfx_labelbands.py`: game 1's pass-72 guard landed - explicit `--tile OFF:X:Y`
  origins that cannot reach `--box` now fail loudly instead of silently rewriting
  nothing (tile_list() + 4 pins in `tests/test_gfx_labelbands.py`).
- `qa_shots.py`: every DIFF row now also writes `work/qa/shots/<screen>_pair.png`
  (JP left, EN right, whole screen x3, package `shotpair`) and prints the path - the
  adjudication stack for baseline breaks. Baseline gate unchanged.
- Package side (used here, tested there): `probeboot`, `zerowindow` (does this ROM
  window paint the screen at all - run it before reading a candidate run), `gfxpatch
  merge` (override-wins with old columns rebased on the base ROM), `gbagfx
  expand5/shot5` (5-bit replicate expansion; the *255//31 error silently zeroed
  tile-vs-screenshot pins in game 1).
- Skill references (`platform-gba.md`, `graphics.md`) updated in this repo too; the
  `sys.argv`/`ensure_env` re-exec trap logged in `docs/skill-gotchas.md`.

### Verification
`python3 -X utf8 tools/check.py` green incl. the new labelbands pins; no ROM or stage
change (build + battery untouched - the pair pngs appear on the next battery run).
