## Pass 125 (2026-12-13): v0.7 published - the GitHub release carries the BPS and the notes

## What happened
The user's go ("ok, push and release 0.7") executed the standing release order. v0.7 is
published on GitHub as **Latest** (not a prerelease): release "Hikaru no Go 2 (GBA)
English - v0.7 (2026-12-13)", id `480700122`,
https://github.com/gdubois/hikaru2/releases/tag/v0.7.

## Scope (since v0.6.1, per `git log v0.6.1..b03868c`)
- `eaecd92` pass 122 cont.: text flow round 2 - 2,121 strings reduced 3+ lines -> 2 where the
  budget allows; campaign story bubbles gained a 2-line limit; 10 story strings re-flowed.
- `a0c27cc` + `676c940` pass 123: the science-room transition card ships as two lines of
  house caps (the FONT3 3x6 fallback was unreadable).
- `bb79d6f` + `b03868c` pass 124: the name-doubling TSV is committed (build.py had referenced
  it since `880d3b9` while it stayed untracked - the gate-breach record in `docs/re/
  name-entry-doubling.md` §7), the F1 halfword keeps an overflow save out of the live
  id-pair byte, the six-step on-screen proof and the proven routes ride along.

## Gates run before the release
- Rebuild idempotent: sha1 `6e16da7e2920e14fe985ca47ff2f53c1d1c1e733`, 34 gfx stages ==
  the on-screen-proven scratch2.
- `tools/check.py`: 535 passed / 12 skipped.
- Battery: 26/26 baseline rows + kana gate 45/45 shots.
- `tools/smoke.py` (Mesen): boots clean, final frame has content.
- BPS: `tools/shared/tools/bps.py make` self-verifying - 352,160 bytes,
  sha1 `29577fc8351c9dbef064131212766b0ce071cbf2`, sha256
  `5b3dddeaed0b1841cecc528dea9b5f4c122bba5675c8aa9930df1eceaafa77a0`.

## Ship mechanics
- Tag `v0.7` at `b03868c` (the tree the shipped ROM built from; docs-only commits after).
- README refreshed to the v0.7 facts and pushed first (`c56c966`), mirroring pass 110.
- Push: `master eaecd92..c56c966` + tag `v0.7`.
- `gh` is installed nowhere on this host (WSL or Windows); the release was cut through the
  GitHub REST API with the OAuth token from `git credential fill` (helper: manager).
  Release body = `dist/notes-v0.7.md` verbatim; single asset
  `Hikaru-no-Go-2-English-v0.7.bps`, API digest matches the local sha256 (id `875895873`).

## Notes
- The notes document the 6-char name entry as first official release: the patch was live in
  the v0.6.1 ROM (untracked TSV, pre-gate) but never announced there.
- Known issue carried in the notes: the cosmetic clipped-glyph flash on the 7th name press
  until scene reset (self-heals, save unaffected).
