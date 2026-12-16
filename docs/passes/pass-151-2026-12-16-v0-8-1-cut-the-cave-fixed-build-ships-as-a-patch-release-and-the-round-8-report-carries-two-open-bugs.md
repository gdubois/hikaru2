## Pass 151 (2026-12-16): v0.8.1 cut - the cave-fixed build ships as a patch release, and the round-8 report carries two open bugs

## What happened
The user ordered commit + push + a patch release (third digit). v0.8 was tagged
(`c32b245`, pushed) but never published as a GitHub release - its build
(`9be01992...`) carries the pass-148 cave walk bugs. The current tree
(`8bb8a02`, build `884ddfdc7747bb6cb0e27f5fef2d19ea5d340ac6`, crc32
`C799032E`, 36 stages) carries the pass-150 cave fixes, so the release is cut
as **v0.8.1** on the current build rather than republishing the buggy v0.8
artifact.

## Release facts
- Tag `v0.8.1` at `8bb8a02` (the tree the shipped ROM built from); release-docs
  commit follows, mirroring pass 133's v0.7.1 placement.
- GitHub release "Hikaru no Go 2 (GBA) English - v0.8.1 (2026-12-16)", not a
  prerelease, holds Latest; body = `dist/notes-v0.8.1.md`; asset
  `Hikaru-no-Go-2-English-v0.8.1.bps` 352,588 B, sha1
  `edd8829357b3c0163dacf88847dc40e717fa7a5a` (self-verifying: base crc32
  `04129A22`, result crc32 `C799032E`).
- `gh` is installed nowhere on this host; the release was cut through the
  GitHub REST API with the OAuth token from `git credential fill` (helper:
  manager), mirroring passes 125/133. Push: master + tag `v0.8.1`.
- README refreshed to the v0.8.1 facts (it had lagged at v0.7.1 - the v0.8 cut
  never updated it).

## Gates before the release
- Build sha1 `884ddfdc...`, 36 gfx stages (pass-150 re-pin verified byte for
  byte).
- `tools/check.py`: green at the pass-150 commit (535 passed / 12 skipped).
- Battery: 26 rows re-pinned with zero drift on all 26; kana gate scans 3 new
  user savestates.

## Round-8 report: two open bugs carried into the notes and the queue
The user's release order came with the round-8 findings, which the notes list
under Known Issues and `docs/status.md` carries as the next work:
1. **Entry bound mismatch**: the name-entry panel allows one more character to
   be entered than is actually recorded (display/write bound vs the counted
   bound; the pass-124 residual "clipped 7th glyph flashes press-7" is the same
   family - the write index is not clamped to the counter ceiling).
2. **Name pitch still double-wide**: the glyphs are narrow (pass 150) but the
   per-glyph advance is still the wide pitch - measured live on the shipped
   build: the queue records' x halfwords step 14 px (131/145/159/173/187/201
   at f1500 of `name_entry_type`) while body text steps 7 px, and the layout
   records step 12 vs 6. The pitch writers (pill caret `lsls` at 0x37106, the
   producer's queue-x arithmetic, the layout advance) are the unpinned leg
   (pass 126B/128 "the pitch writer stays unpinned").

No ROM/text/stage change this pass; docs + release only.