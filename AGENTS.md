# Hikaru no Go 2 (GBA, `AKEJ`, 16 MB) English translation

Skill: translate-retro-game (`$SKILL` = `python3 tools/skill.py`) - read it before ROM, text or graphics work.
This game has **no upstream patch**: extraction, translation and graphics redraw are all in scope (phases 1-9).
Hard limit of 2 subagents at a time.

## Commands (run from repo root)
- Build:    `python3 -X utf8 build.py`  ->  `build/Hikaru no Go 2 (English).gba` (checks `rom.sha1`, copies base, applies `GFX_STAGES` TSVs with drift + write-range asserts; 33 gfx stages - plate/blob stages + the engine-code stages - then the text overlay via `tools/textins.py` as its own step; `tools/gfx_scratch.py` replays the same pipeline onto a ROM under `work/` for subagent proofs)
- Check:    `python3 -X utf8 tools/check.py` (pytest; `tools/hooks/pre-commit` runs it - a fresh clone needs `git config core.hooksPath tools/hooks` once). Tool tests that fixture on the game-1 dump skip here; their gate is `../hikaru`.
- Smoke:    `python3 -X utf8 tools/smoke.py "build/Hikaru no Go 2 (English).gba" --smoke` (Mesen through `tools/mesen/mesen`; `smoke.py` sets `DOTNET_ROOT` to the vendored `tools/dotnet`, writes to `work/qa/smoke`, and takes `boot.txt` as its route)
- Reach a screen: `tools/mgba_run.py ROM --frames N --route tools/routes/<name>.txt --shot F[,F] [--poke F:ADDR:VAL] [--probe F --dump vramfull:0:131072=v.bin --dump palette:0:1024=p.bin]` (`mgba_run` preloads `tools/mgba-build/mgba-shim.so` itself). Every route header documents its exact command + proven frame map - READ the route file before trusting its name. Warp past name entry: `--poke 800:0x0202A9A8:6` (screen-phase u16 at `0x0202A9A8`, zeroed by scene init f776). Proven cold: title, name_entry(+female), menu, 3 mode entries, mgmt, rankrec, options, warp_menu, the freeplay match chain (`freeplay_game/menu/resign/quit.txt`: opponent select -> rules -> live goban f6200, SELECT menu f6300, result f7800, quit auto-saves), the in-match options panel (`freeplay_options.txt`: SELECT -> down*4 -> A, panel settled f7650/f7900), the survival ladder (`survival_course/game/normal.txt`, pass 30), and campaign story dialogue (`campaign_story.txt`, cursor-warp recipe for any story line in `docs/re/ramwp.md`). `boot.txt` is game 1's keys: it only clears the KONAMI splash here.
- Screen battery (drawn text): `tools/qa_shots.py` (coordinator-run) over `tools/qa_tour.py` `SCREENS` - game 2's table, 26 screens incl. the freeplay match chain (the badge row gates the 中断 -> OPEN card badge at f7500; `freeplay_options` the in-match panel at f7900), survival ladder, campaign story and problem-course quiz rows; `--update-baseline` re-measures and rewrites `tools/qa_baseline.tsv` (run it after any change that moves a diff footprint). Add rows as new routes are proven; a row compares only its LAST shot frame, so a mid-route screen needs its own row. NEVER rebuild while a battery runs (mmap SIGBUS).
- Probe: `tools/vramfind.py v.bin ROM` then `tools/shared/tools/vramsum.py` (which ROM ranges fed a screen), `tools/lzmatch.py v.bin ROM LZDIR` (are the leftovers LZ or runtime-blitted?), `tools/shared/tools/blobs.py p.bin ROM`, `tools/txtmap.py ROM --tsv T` (SJIS banks, delimiting, pointer tables), `tools/freespace.py ROM`, `tools/mgba_sweep.py`, `tools/sentinel.py`, `tools/hgmap.py --list`, `tools/romkin.py A.gba B.gba`, `tools/gbagfx.py lz ROM --out DIR`; the seam tool is `tools/shared/tools/coupling.py`, this repo's inventory `docs/re/seam.tsv`, stay verdicts `docs/re/tool-seam.md`. Sweep cost ~2 s per window at `--step 0x2000` - sweep the ranges recon names, not the 16 MB cart.
- Release:  `python3 -X utf8 tools/shared/tools/bps.py make "rom/Hikaru no Go 2 (Japan).gba" "build/Hikaru no Go 2 (English).gba" dist/NAME.bps` (self-verifying; never publish without the user)

## Paths
- Base ROM: `rom/Hikaru no Go 2 (Japan).gba` (gitignored; SHA-1 `c2ba3a59…22869908`, pinned in `rom.sha1`). Runtimes `tools/mesen/`, `tools/dotnet/`, `tools/mgba-build/` are gitignored copies from `../hikaru`; `mGBA-0.10.5-win64/` is the user's Windows build, unused by the harness.
- Shared tool package: `github.com/gdubois/gba-re-tools`, submodule at `tools/shared` (added 2026-11-25, `!tools/shared/` in `.gitignore`). **In use since the extraction pass (2026-11-25)**: `tools/shared/tools/` holds the game-agnostic tools - ROM always an argument, no game address baked - called as `tools/shared/tools/<name>.py ROM ...`, with their logic tests in `tools/shared/tools/tests/` (collected by `pytest.ini`). A repo tool reaches them with `sys.path.insert(0, os.path.join(TOOLS, "shared", "tools"))`. What stayed here by design: the generic-classed tools that need a repo helper (`mgba_run.py`, `mesen_qa.py`, `gbagfx.py`, `hg05.py`, `slots.py`) or bake a route/table, plus the gate tools (`check.py`, `check_rom.py`, `textindex.py`, `splitstatus.py`, `skill.py`) - list and one-line reasons in `docs/re/tool-seam.md`. The mGBA boot seam and the one `--poke` grammar live in the package too - `tools/shared/tools/mgba_env.py` (pass 43 deleted this repo's `mgba_boot.py`); a bare `import mgba_env` above the bindings is the whole preamble. The savestate bridge is package-side as well since pass 91 (`ss_warp`, `ss_save`, `ss_disp`, `ss_obj`; this repo's `mgba_state.py`, `ss_disp.py`, `ss_obj.py` were deleted, `objmap.py` stays here). Seam measured with `python3 -X utf8 tools/shared/tools/coupling.py` from the repo root (2026-12-10, pass 111): **142 tools here, 28 generic-classed** (all triaged - the pass-42 cut moved `plate_core.py` into the package, pass 43 deleted `mgba_boot.py`, pass 91 promoted the savestate lookers, pass 111 moved `pillcapsules.py` out and shimmed `gfx_unstage.py` in), 44 tests of which 30 assert shipped addresses (those stay), 110 of 186 files juggle `sys.path` to reach `tools/`. Inventories: `docs/re/seam.tsv` (+ stay verdicts `docs/re/tool-seam.md` - pass 46 moved them out of the package). `generic` is a filter, not a verdict. Confirmed-dead game-1-coupled scripts are quarantined in `tools/worked_examples/` as worked examples (ruling 10, pass-41), NEVER run against this ROM.
- Text: **extracted** - `tools/textex.py extract|reassemble|coverage` over the 103 pointer tables in
  `docs/re/text-tables.tsv` + a record pass + an inline script-stream pass -> `text/` (one TSV per
  table/stream + `text/CONTROL.md`); 7,380 slots / 6,945 strings; reassemble is byte-exact on
  **215/215 streams**, coverage reports 0 unaccounted pad bytes, both pinned in `tests/test_textex.py`.
  `coverage` is pad accounting, not a leftover report - slots still pointing at Japanese come
  from `tools/jptwin.py --emit` (a string is claimed once, so other slots reaching it stay JP).
  Encoding cp932 (plain `shift_jis` raises on `0x8740/41`); slots are plain `0x08000000|offset`
  repoints - 89.7 % of the inline strings have zero in-place headroom, so English goes to the
  `0xFB4488` tail (310,136 B, ~10 % slack for the whole corpus); the record + inline passes folded
  in the pool text the tables miss (296 `rec` + 5,557 `inline` strings; the leftover pad is proven
  zero/binary - `docs/re/text.md` Phase-4 extension + Phase-4 remainder). Insertion:
  `tools/textins.py ROM --en text/EN/slots.tsv --out SCRATCH` (slot-address -> English overlay;
  marker build proven on-screen 2026-11-25, YES/NO at confirm_dialog f1010; `inline` story slots repoint
  the same way - the campaign bubble reads TSUTSUI! at campaign_tutorial f4835 (pass 16).
  Findings: `docs/re/text.md`. Graphics: `docs/re/graphics.md` (HG03/HG04 parse unchanged; the record ->
  atlas/palette pairing rule is in it, pass 03).
- Two-dump analysis: `docs/re/kinship-with-game1.md`. Status: `docs/status.md`. Decisions: `docs/decisions.md`. RE index: `docs/re/README.md`. Method: `docs/re/method.md`. Tool map: `tools/README.md`. Traps already paid for: `docs/skill-gotchas.md`. Fonts/licences: `docs/fonts.md`. Standards: `docs/coding-standards.md` (read at review); graphics-copy review pass: `docs/reviewer-brief.md`.
- Glossary: `glossary.md` (the game dictionary), seeded from game 1; 31 of its terms are confirmed present in this ROM.
- Translation copy rules: `tools/shared/TRANSLATION-RULES.md` (**FINAL 19-rule set, binding**, both games, shipped strings included; decisions.md 20/21/22).

## Rulings
- NEVER waste tokens on filler interjections - `Hmm`/`hmm` and the like are forbidden in reasoning and replies; they convey nothing. Open with the fact, the decision, or the next action.
- Edit source files only with the file-edit tool; probe scripts read/analyse, never sed/heredoc rewrites.
- Names/terms follow the game-1 v0.3 English names in `glossary.md`; honorifics kept; Western name order and the fitting ladder per the shared rules file (decisions.md 20).
- Graphics text is in scope, all of it redrawn to English; the title logo and decorative background kanji stay Japanese (carried from game 1 ruling 8 - re-confirm with the user before the first title pass).
- Pre-approved run: continue through phase checkpoints and report at the end; update `docs/status.md` at every phase end.
- Never push the patch release or this repo without the user's say-so. EXCEPTION (user's standing
  order 2026-11-25): any fix/change in the shared tool repo `tools/shared/` must be tested
  (`tools/shared/tools/tests/` green, coding standards followed), committed in the submodule AND pushed
  to `origin/main` so the game-1 translation benefits; then bump the submodule pointer here.
- Max 2 subagents running at once; queue further slices in `docs/status.md` and dispatch as slots free.
- A live subagent never runs `build.py`, never writes `build/`, never runs `tools/qa_shots.py` - it proves its work on a scratch ROM (`--scratch work/gfx/pNN/scratch.gba`) and on-screen shots through `mgba_run.py`. The coordinator owns the build, the battery, smoke and the BPS. A **stage-TSV change** needs the coordinator to run `build.py` from the subagent's worktree *before* it commits - the stage-row gate reads the built ROM, so a fresh `new` byte fails until then: the subagent pings `agent://Main` "commit point", waits, then commits code + TSV + tests + entry as one green commit.
- Keep analysis code: anything reusable goes into `tools/` and gets committed; never delete a probe once it answered a question.

## Status
`docs/status.md` is the standing state only (Resume here / Done / In progress / Next / Open bugs, plus the Pass log list). The pass log is one file per entry in `docs/passes/`: add an entry as a new file plus its line in the list (`tools/splitstatus.py --check` is pytest-gated), and rewrite the `Resume here` block at the end of every session or phase end.
