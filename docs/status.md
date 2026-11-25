# Status

## Resume here (2026-11-25, after pass 03)
- **No translation has started** (user ruling 2026-11-25: tools and knowledge first). Phase 0 done; Phase 1
  (recon) partly done - text architecture, container families, LZ facts, free space, three routes; the
  graphics-text survey is not. `docs/passes/pass-01-...-2026-11-25.md`,
  `docs/passes/pass-02-shared-tool-package-seeded-seam-measured-2026-11-25.md`.
- **The shared tool package is in use**: submodule `tools/shared` -> `github.com/gdubois/gba-re-tools`
  holds 25 game-agnostic tools at `tools/shared/tools/<name>.py` plus their logic tests, the seam tool
  `tools/shared/tools/coupling.py` and the inventories `tools/shared/seam-*.tsv`. Repo tools reach them with
  `sys.path.insert(0, os.path.join(TOOLS, "shared", "tools"))`; the 17 generic-classed tools that stayed and
  the reason for each are listed in `tools/shared/README.md` and `docs/passes/pass-03-...-2026-11-25.md`.
  Ruling `docs/decisions.md` 12; `AGENTS.md` Paths carries the numbers.
- Nothing is patched: `build.py` is an identity build, `patches/` is empty, `GFX_STAGES` is `()`,
  `docs/text-index.tsv` has 7 open rows.
- Proven at seeding, don't re-prove it:
  - `python3 -X utf8 build.py` accepts the pinned dump (`tools/check_rom.py`) and writes
    `build/Hikaru no Go 2 (English).gba` whose sha1 equals the base ROM's `c2ba3a59…22869908` (identity),
    plus the `.sha1` sidecar QA tools check.
  - The headless harness boots this ROM: `tools/mgba_run.py "rom/Hikaru no Go 2 (Japan).gba" --frames 4000
    --route tools/routes/boot.txt --shot 3600` runs and writes frames. f300 is the KONAMI/copyright splash,
    f3600 is a sky transition - **`boot.txt` is game 1's key sequence and does not reach this game's menu**.
  - `python3 tools/skill.py` prints this repo's vendored skill; `python3 -X utf8 tools/textindex.py --check`
    is clean on the empty catalogue; `python3 -X utf8 tools/shared/tools/coupling.py` measures the tool layer.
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

- **Shared tool extraction (ruling 12), 2026-11-25** - entry:
  `docs/passes/pass-03-shared-tool-extraction-landed-2026-11-25.md`. 25 tools moved into
  `tools/shared/tools/`, every caller here updated, `tools/check.py` green after the cut.

## In progress
- Nothing running; no subagents dispatched.

## Next
1. **`smoke.py`'s first-flag-is-the-ROM-path bug** is still owed to game 1 (`tools/smoke.py` is a copy of
   game 1's). The extraction pass that used to sit here landed - entry
   `docs/passes/pass-03-shared-tool-extraction-landed-2026-11-25.md`.
2. **Finish Phase 1's graphics-text survey**: the title card (by f4100) logo/text source - nine HG04 records
   in `0xEE124C`-`0xF00E18` are the candidates, the `0xF447D0` atlas is only the sky backdrop; the record ->
   BG map/palette pairing table (count-matched HG02/HG05 pairs at `0xF500E0`/`0xF50188`, `0xF54AF0`/`0xF54B20`,
   `0xF54E90`/`0xF54EC0` are the lead); routes past name entry, then `tools/qa_tour.py` `SCREENS` and
   `tools/qa_shots.py` for the drawn-text battery.
3. **HG02 tag constant, HG05/HG06 grammars** - only if a target turns out to live in those families.
4. **Text extraction plan** (Phase 3-4, after the user lifts the freeze): walk the 101 tables first, then the
   record-embedded pointers; append English to the `0xFB4488` zero tail and repoint.

## Open bugs
- None.

## Pass log
One file per entry, listed below; `grep -rn "pass 49" docs/passes/` finds one by number. A new entry is a new file (heading slugged, lowercase) plus its line here - `python3 tools/splitstatus.py --check` fails on a file that is missing from the list or missing from disk.

- docs/passes/pass-00-seeded-from-game-1-2026-11-25.md
- docs/passes/pass-01-phase-1-recon-text-atlases-routes-2026-11-25.md
- docs/passes/pass-02-shared-tool-package-seeded-seam-measured-2026-11-25.md
- docs/passes/pass-03-shared-tool-extraction-landed-2026-11-25.md
