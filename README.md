# Hikaru no Go 2 (GBA) - English translation

A fan translation of **Hikaru no Go 2** (Game Boy Advance, Konami/KCEJ, 2002; JP-only; header
`HIKARUNOGO2`, game code `AKEJ`, 16 MB). Japanese ROM required and **not included** - no ROM or
savestate may be committed here (`.gitignore` and the pre-commit hook both enforce it).

Status: **seeded 2026-11-25, Phase 1 (recon) not started**. This game has no upstream translation to
build on, so text extraction, translation and redrawn graphics are all in scope - unlike
[`../hikaru`](../hikaru), where the game-1 text came from the open-source hikago v0.3 patch. See
`docs/status.md` for the standing state and `docs/re/kinship-with-game1.md` for how far the two games
actually share anything.

## Commands

| what | command |
|---|---|
| build | `python3 -X utf8 build.py` - identity build until stages exist |
| check | `python3 -X utf8 tools/check.py` - the pytest gate, also run by `tools/hooks/pre-commit` |
| smoke | `python3 -X utf8 tools/smoke.py --out work/qa/smoke --route tools/routes/boot.txt --smoke` |
| reach a screen | `tools/mgba_run.py ROM --frames N --route tools/routes/<name>.txt --shot F` |

A fresh clone needs `git config core.hooksPath tools/hooks` once, or the commit gate is dead.

## Layout

- `AGENTS.md` - the agent instruction file (commands, paths, rulings); `CLAUDE.md` imports it.
- `docs/` - `status.md` (standing state + pass log), `decisions.md`, `coding-standards.md`,
  `reviewer-brief.md`, `skill-gotchas.md`, `fonts.md`, `re/` (reverse-engineering notes).
- `tools/` - the tool layer, copied from the game-1 repo; `tools/README.md` maps it and
  `tools/coupling.py` reports which tools are game-1-specific.
- `rom.sha1` pins the dump the build refuses to run without; `rom/`, `build/`, `work/`, `dist/` are
  gitignored.
- `glossary.md` - names and terms, seeded from game 1.

The tool layer is shared by design: after game 2's Phase 1 names the real differences it becomes a
package consumed by both repos (rulings 29 + 30 in `../hikaru/docs/decisions.md`).

See `LICENSE` for the code's terms; the ROM and its art belong to Konami.
