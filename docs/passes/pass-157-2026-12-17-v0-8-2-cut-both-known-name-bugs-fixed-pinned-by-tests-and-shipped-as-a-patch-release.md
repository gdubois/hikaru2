## Pass 157 (2026-12-17): v0.8.2 cut - both known name bugs fixed, pinned by tests, and shipped as a patch release

## What happened
The user ordered commit + push + a patch release (third digit). v0.8.1 carried two known
bugs: the entry panel accepted one more character than was recorded (fixed pass 152, the
guard cave), and the name advanced at double the body pitch (fixed passes 154/155, the
queue + layout pitch trampolines). Pass 156 pinned both with seven capstone regression tests.
The current tree (`3133059`, build
`6311d96476a82d8706954e6f21cd50d5e473619c`, crc32 `EFA3606A`, 38 gfx stages) carries both
fixes, so the release is cut as **v0.8.2** on the current build rather than republishing
the buggy v0.8.1 artifact.

## Release facts
- Tag `v0.8.2` at `3133059` (the tree the shipped ROM built from); the release-docs
commit follows, mirroring pass 151's v0.8.1 placement.
- GitHub release "Hikaru no Go 2 (GBA) English - v0.8.2 (2026-12-17)", not a prerelease,
holds Latest (release id `486045952`); body = `dist/notes-v0.8.2.md`; asset
`Hikaru-no-Go-2-English-v0.8.2.bps` 352,777 B (asset id `894810013`, sha256
`17ad1989bf76973b026f5a4050d7f6e0faacadddcccabe0d42d171d2fd802d79`, byte-identical to the
local file), sha1 `4b24ed2cb21198a813ddf510178fe408698fdd76` (self-verifying: base crc32
`04129A22`, result crc32 `EFA3606A`).
- `gh` is installed nowhere on this host; the release is cut through the GitHub REST API
with the OAuth token from `git credential fill` (helper: manager), per the pass 125/133/151
precedent.

## Verification
- Clean rebuild from the tagged tree reproduces sha1 `6311d964...` byte for byte.
- `tools/check.py` green: 553 passed / 12 skipped, including the seven pass-156 regression
tests pinning the guard cave and both pitch trampolines at the disassembly level.
- The BPS is self-verifying against the Japanese dump (base crc32 `04129A22`, result
crc32 `EFA3606A`); a wrong base fails loudly.
- On-screen name fixes + the 26-row battery zero-drift were verified in the round-8 closure
(passes 155/156, fresh vision pass `1ffcbb3`) against this byte-identical 38-stage build;
this release's ROM is the same image.

No ROM/text/stage change this pass; docs + release only.