## Pass 00 - seeded from game 1 (2026-11-25)

`../hikaru2` starts as a copy of `../hikaru`'s machinery with all of game 1's **work** removed.

**Why a copy first:** `python3 -X utf8 tools/coupling.py` says 87 of the tool layer's 128 scripts bake
game-1 addresses, offsets, tile codes or ROM names; 41 are generic. Extracting a shared package would mean
parameterising the 41 now and re-measuring against a dump with no findings yet. The measurement and the
decision are rulings 29 and 30 in `../hikaru/docs/decisions.md`; the ROM-side relationship is
`docs/re/kinship-with-game1.md`.

**Copied:** `tools/` (including `mgba-build/` with the prebuilt `libmgba.so`, `mgba_run/sweep/state/warp`,
`mesen/`, `dotnet/`), `tests/`, `pytest.ini`, `build.py`, `rom.sha1`, `.gitignore`, `.gitattributes`,
`.claude/`, `.codex/`, `.opencode/`, `.agents/skills/translate-retro-game/`, the skill's `assets/skill.py`
as `tools/skill.py`, and the process docs (`coding-standards`, `reviewer-brief`, `skill-gotchas`, `fonts`).
`tools/README.md` now opens by naming which scripts are game-1 probes.

**Pruned:** `text/` (25 MB of game-1 extracted text), `patches/`, `docs/text-index.{tsv,md}`, `docs/re/*`
(game-1 RE), `docs/passes/*`, `docs/status.md`, `docs/decisions.md`, `tools/rom.tsv`, `tools/plate_base.png`,
the game-1 `scripts/`, and **14 tests that gate game 1's shipped art** (`test_gfx_{barwords,begpage,bubbles,
labels,link,linkmsg,matchlabels,marquee,namebuttons,panel,plate,rankdown,rankup,tabs}.py`). Those tests read
`patches/gfx_*.tsv` and game-1 offsets; their gate lives in `../hikaru`. The tool tests that fixture on the
game-1 ROM (`test_atlas_codec`, `test_gfxpatch`, `test_hgmap`, `test_scriptmap`, `test_audit`, `test_text2`,
`test_session`) were **kept**: they skip while `rom/` holds no game-1 dump and will be pointed at game-2
fixtures during Phase 1. `tests/test_textindex.py::test_probes_can_record_findings` now skips while the
catalogue has 0 rows, so it re-arms itself when Phase 1 records targets.

**Seeded fresh:** `AGENTS.md` (34 lines) + `CLAUDE.md` (`@AGENTS.md`), `README.md`, `rom.sha1`
(`c2ba3a59aaa0a6f607d570500f4d085222869908` for `rom/Hikaru no Go 2 (Japan).gba`), `docs/decisions.md` (11
rulings: 5 carried from game 1 by copy, 6 new to this repo), `docs/status.md`, this entry, `docs/re/{README,upstream,
method,kinship-with-game1}.md`, `patches/README.md`, and `docs/text-index.tsv` with the tool's header and no
rows. `build.py` is an **identity build** - it checks the dump, copies the base ROM to
`build/Hikaru no Go 2 (English).gba`, writes the sidecar sha1, and keeps the stage machinery of game 1's
`build.py` behind an empty `GFX_STAGES` tuple so the stage-shape test stays live. `glossary.md` is game 1's
term table with a header saying which facts are inherited and unverified here.

**Verified at seeding:** `rom ok`; the identity build reproduces the pinned sha1; `tools/skill.py` prints the
vendored path; `tools/mgba_run.py` boots this ROM and shoots frames (`boot.txt` reaches the KONAMI splash at
f300 - f3600 is still a transition, so menu routes need new keys); `tools/textindex.py --check` clean; the
suite green (52 passed, 12 skipped) after the prunings above; Mesen smoke on the identity build green
(`smoke ok: final frame has content`, ~17 s); and the commit gate proven both directions - a canary failing
test made `git commit` exit 1 with `pre-commit: check failed: python3 -X utf8 tools/check.py`, and deleting it
let the seed commit land.

**Fixed while verifying:** `tools/smoke.py` took its first flag as the ROM path (so `smoke.py --smoke` died in
`emu.py`'s argument parser) and defaulted to game 1's build output name. Both fixed here; `../hikaru` still
has the parser bug.
