## Pass 133 (2026-12-14): v0.7.1 cut - the text-flow rebalance and the name-field-left shift ship as a patch release

## What happened
The user's go ("cut a 0.7.1 and then investigate the player name narrow body text!")
executed the standing release order for the round that closed after v0.7. v0.7.1 is
published on GitHub as **Latest** (not a prerelease): release "Hikaru no Go 2 (GBA)
English - v0.7.1 (2026-12-14)", body `dist/notes-v0.7.1.md`, single asset
`Hikaru-no-Go-2-English-v0.7.1.bps` (352,112 B, sha1 `356120e85fd508bdd01e827c075fa254ca27d0b3`,
sha256 `c0b945f5b729249932750036e810b449d0ec4170edec96c28806b15c3dff6991`; base crc32
`04129A22`, result crc32 `1374004E`).

## Scope (since v0.7, per `git log v0.7..2e7b96e`)
- `95aba9d` pass 126: the corpus rebalance repacks 846 multi-line slots at word
  boundaries inside proven surface budgets - unnecessary line breaks gone corpus-wide
  (classroom dialogue, tutorial bubbles, story bubbles).
- `2e7b96e` pass 127: the name run shifts left inside the pill - template x origin
  0x91 -> 0x83 and caret base one pitch; ink start 145 -> 131 inside a ~122-229 px face.
- New gate `tests/test_rebalance.py` (4 tests): the corpus must stay balanced - a
  mergeable break or an over-cap re-wrap reintroduced into `text/EN/slots.tsv` fails
  pytest here; plus policy pins (story collapse, problem-region line-count keep,
  no churn outside proven budgets).

## Gates run before the release
- Rebuild: `build/Hikaru no Go 2 (English).gba` sha1
  `ae5a86fba35e7232d2aef0e7ccaf20a23b78cf04`, 35 gfx stages.
- `tools/check.py`: 540 passed / 12 skipped (536 + the 4 new gate tests).
- Battery: 26/26 baseline rows + kana gate 46 shots.
- `tools/smoke.py` (Mesen): boots clean, final frame has content.
- BPS: `tools/shared/tools/bps.py make` self-verifying - 352,112 bytes.

## Ship mechanics
- Tag `v0.7.1` at `2e7b96e` (the tree the shipped ROM built from; docs-only commits
  after ride on master).
- README refreshed to the v0.7.1 facts and committed with the release docs.
- `gh` is installed nowhere on this host; the release was cut through the GitHub REST
  API with the OAuth token from `git credential fill` (helper: manager), mirroring
  pass 125. Push: master + tag `v0.7.1`.

## Known issue carried in the notes
Player names still render at the wide pill pitch (16x16 box, 24 px advance). The
narrow composer-art swap is RE-blocked after five bounded runs (pass-129 addenda
1-4): the blit reads its glyph source positionally from a code-indexed slice and the
caller-side slice rule is unpinned; a blind patch is forbidden. The user funded the
investigation to continue: run 6 is the EWRAM read-watchpoint trace (printer record
fields + carrier src during typing), dispatched right after this release.
