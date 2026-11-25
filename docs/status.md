# Status

## Resume here (2026-11-25, mid Phase 1)
- **Phase 0 done; Phase 1 (recon) partly done** - text architecture, container families, LZ facts, free
  space and two routes are settled; the graphics-text survey is not. Entry:
  `docs/passes/pass-01-phase-1-recon-text-atlases-routes-2026-11-25.md`. Nothing is patched yet: `build.py` is
  still an identity build, `patches/` is empty, `GFX_STAGES` is `()`, `docs/text-index.tsv` has 7 open rows.
- Proven at seeding, don't re-prove it:
  - `python3 -X utf8 build.py` accepts the pinned dump (`tools/check_rom.py`) and writes
    `build/Hikaru no Go 2 (English).gba` whose sha1 equals the base ROM's `c2ba3a59…22869908` (identity),
    plus the `.sha1` sidecar QA tools check.
  - The headless harness boots this ROM: `tools/mgba_run.py "rom/Hikaru no Go 2 (Japan).gba" --frames 4000
    --route tools/routes/boot.txt --shot 3600` runs and writes frames. f300 is the KONAMI/copyright splash,
    f3600 is a sky transition - **`boot.txt` is game 1's key sequence and does not reach this game's menu**.
  - `python3 tools/skill.py` prints this repo's vendored skill; `python3 -X utf8 tools/textindex.py --check`
    is clean on the empty catalogue; `python3 -X utf8 tools/coupling.py` measures the tool layer.
  - Mesen smoke on the identity build: `python3 -X utf8 tools/smoke.py --smoke` -> `smoke ok: final frame has
    content`, exit 0 in ~17 s (`work/qa/smoke/`). `python3 -X utf8 tools/check.py` is green: 52 passed,
    12 skipped (the skips fixture on the absent game-1 dump).
  - The commit gate works: a canary failing test made `git commit` exit 1 with `pre-commit: check failed:
    python3 -X utf8 tools/check.py`; deleting it let the commit land. `core.hooksPath = tools/hooks` is set.
- Dump facts (`tools/romkin.py`; write-up `docs/re/kinship-with-game1.md`): header `HIKARUNOGO2` / code
  `AKEJ` / maker `A4`, 16 MB; SJIS text, 13169 distinct runs of >= 4 multibyte chars spanning
  `0x2050-0xfb3b6f`; 103184 aligned u32 pointers, 11935 of them landing on SJIS lead bytes; `HG` container
  families `HG01` 276, `HG02` 1333, `HG03` 590, `HG04` 285, `HG05` 1333, `HG06` 941; 310136 B of `0x00`
  free at the tail (14 % of the cart is `0x00`/`0xFF`).
- Settled in pass 01, don't re-derive it: SJIS + NUL pools, `0x81AB` = line break; text banks `0x700000`-`0x7D0000`
  (bulk), `0x6B0000`-`0x6DA000`, `0xF00000`-`0xFB4000`; 6882 pointers at run starts, 101 contiguous tables with
  1104 slots (`docs/re/text-tables.tsv`), the rest in code literal pools and stride-8..0x58 records; free space =
  310,136 B zero tail at `0xFB4488` + small `0x1E60` runs near `0xE1A000`, no 0xFF cave >= 2 KiB; HG03/HG04 parse
  unchanged, HG02/05/06 do not, `hgmap.py`'s table has no twin; LZ77 present (2136 blocks, 63,273 B); the
  name-entry atlas is HG04 `0xF447D0` (740 bpp=8 tiles) with HG03 palettes `0xF44164`/`0xF441B4`; routes
  `title.txt` and `name_entry.txt` are proven cold (the title wants two START presses).

## Done
- **Phase 0 (scaffold), 2026-11-25** - entry: `docs/passes/pass-00-seeded-from-game-1-2026-11-25.md`.
  Dump pinned in `rom.sha1`; identity `build.py`; pytest gate `tools/check.py` wired to
  `tools/hooks/pre-commit`; skill vendored under `.agents/skills/`; tool layer, process docs and glossary
  copied from `../hikaru`; `docs/text-index.tsv` seeded with its header and 0 rows; `patches/README.md`
  documents what lands there.

## In progress
- Nothing running. Phase 1 continues with the items under Next.

## Next
1. **Title-screen tile source** (`mgba_run.py --route tools/routes/title.txt --dump vramfull:0:131072 --shot 540`,
   then `vramfind.py` | `vramsum.py`): settles whether the `PUSH START BUTTON` / copyright band is baked art or a
   blitted font, and locates the title atlas (g02). This is the glyph-cell question in `docs/re/graphics.md`.
2. **Find the record -> BG map/palette pairing table** for this dump (game 1's `hgmap.py` `0x2CF250` equivalent),
   then map name-entry cells to tiles in HG04 `0xF447D0` and draw the first g01 replacement.
3. **Routes past name entry** (OK from the keyboard -> what?): more screens, then rewrite `tools/qa_tour.py`
   `SCREENS` and run `tools/qa_shots.py` for the drawn-text survey that finishes Phase 1.
4. **HG02 tag constant, HG05/HG06 grammars** - only needed if a target turns out to live in those families.
5. **Text extraction plan** (Phase 3-4): walk the 101 tables first, then the record-embedded pointers; append
   English to the `0xFB4488` tail and repoint.
6. **Port-back discipline** until the shared tool package is extracted (ruling 9): list any generally useful tool
   fix made here so `../hikaru` can take it. Owed there: `tools/smoke.py` treated its first flag as the ROM path,
   so `smoke.py --smoke` died in `emu.py` argument parsing - fixed here by picking the first non-flag argument;
   game 1 has the same bug.

## Open bugs
- None.

## Pass log
One file per entry, listed below; `grep -rn "pass 00" docs/passes/` finds one by number. A new entry is a new
file (heading slugged, lowercase) plus its line here - `python3 tools/splitstatus.py --check` fails on a file
that is missing from the list or missing from disk.

- docs/passes/pass-00-seeded-from-game-1-2026-11-25.md
- docs/passes/pass-01-phase-1-recon-text-atlases-routes-2026-11-25.md
