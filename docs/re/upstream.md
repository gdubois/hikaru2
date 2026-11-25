# What exists out there (checked 2026-11-25)

**Nothing to build on for this game.** There is no public English patch for *Hikaru no Go 2* (`AKEJ`).

| Source | What it is | Use here |
|---|---|---|
| `romhacking.net/translations/1026` | *Hikaru no Go* (game 1) patch, v0.3, 2026-01-23, ~358 downloads, author `macmillan1333` (also `shawn46` / `macman` in older threads). **Text only** - no graphics-text redraw. That patch is the working repo at `../hikaru` and its `.bps` is applied by that repo's `build.py`. | Names/terms only. It does **not** apply to this dump (measured in the game-1 session: the v0.3 patch expects game 1's offsets) |
| Ricardo Bittencourt's game-1 English patch (mirrored at cdromance, page updated 2017-09-15) | Older text-only game-1 translation | Not used; game 1's repo settled on v0.3 |
| Reddit `r/trimui` thread, 2026-04 | An **unreleased ~80 % text-only** *Hikaru no Go 2* patch, handed out 2026-08 by Google Drive on request; not open source (recorded in `kinship-with-game1.md`) | Nothing to build on unless the user obtains a copy; if they do, it goes untracked with its sha1 here |

Re-check with: web search for `"Hikaru no Go" 2 GBA translation patch` (romhacking.net translations,
gbatemp, gamebrew, cdromance). The 2026-11-25 pass returned nothing for game 2.

## Untracked local inputs

Game 1 keeps some upstream material out of git (its `docs/re/upstream.md` lists sha1s); none of it is
present here. If game-2 material is ever fetched - a dump of the unreleased patch, screenshots of the real
cartridge - it goes **untracked** (`.gitignore` already covers `*.zip`, `rom/`, `work/`) with its sha1
recorded here, and `tools/textindex.py`'s `UNTRACKED` list extended so the catalogue check skips it.

**Never commit a ROM or a ROM-derived full image.**
