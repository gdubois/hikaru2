# Status

## Resume here (2026-11-25, repo seeded from `../hikaru`)
- **Phase 0 is done; Phase 1 (recon) has not started.** Nothing is patched: `build.py` makes an identity
  build, `patches/` is empty, `build.py`'s `GFX_STAGES` is `()`, and `docs/text-index.tsv` has 0 rows.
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

## Done
- **Phase 0 (scaffold), 2026-11-25** - entry: `docs/passes/pass-00-seeded-from-game-1-2026-11-25.md`.
  Dump pinned in `rom.sha1`; identity `build.py`; pytest gate `tools/check.py` wired to
  `tools/hooks/pre-commit`; skill vendored under `.agents/skills/`; tool layer, process docs and glossary
  copied from `../hikaru`; `docs/text-index.tsv` seeded with its header and 0 rows; `patches/README.md`
  documents what lands there.

## In progress
- Nothing.

## Next
1. **Phase 1 recon.** Open questions are in `docs/re/method.md`: does the `HG` container decode with
   `tools/atlas_codec.py` / `tools/hgmap.py` unmodified, is any payload compressed, where are the text
   pointer tables, does the text-table column shape match game 1's - then the graphics-text survey. Record
   findings with `tools/textindex.py --found` and in `docs/re/`.
2. **Routes.** Only `boot.txt` exists, and it is game 1's keys. Until `tools/routes/` and `tools/qa_tour.py`
   `SCREENS` are re-derived for this game, no screen is reachable and no drawn-text battery can run.
3. **Port-back discipline** until the shared tool package is extracted (ruling 9): list any generally useful
   tool fix made here so `../hikaru` can take it. Owed there: `tools/smoke.py` treated its first flag as the
   ROM path, so `smoke.py --smoke` died in `emu.py` argument parsing - fixed here by picking the first
   non-flag argument; game 1 has the same bug.

## Open bugs
- None.

## Pass log
One file per entry, listed below; `grep -rn "pass 00" docs/passes/` finds one by number. A new entry is a new
file (heading slugged, lowercase) plus its line here - `python3 tools/splitstatus.py --check` fails on a file
that is missing from the list or missing from disk.

- docs/passes/pass-00-seeded-from-game-1-2026-11-25.md
