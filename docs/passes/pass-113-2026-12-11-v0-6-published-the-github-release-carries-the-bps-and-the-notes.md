## Pass 113 (2026-12-11): v0.6 published - the GitHub release carries the BPS and the notes

## Report

The user said publish. v0.6 is live at
https://github.com/gdubois/hikaru2/releases/tag/v0.6 - "Hikaru no Go 2 (GBA) English -
v0.6 (2026-12-11)", published 11:20:56Z, not a prerelease, holding the Latest slot. Tag
`v0.6` points at build commit `ac14749a42664e766470376ff538ca07b264dca0` - the tree the
shipped ROM was built from (09:57Z build; the closeout and README commits after it are
build-neutral), the same shape as v0.4/v0.5.

Release body = `dist/notes-v0.6.md`, 2,340 B: the API returns it byte-identical plus gh's
trailing newline. Asset `Hikaru-no-Go-2-English.bps`, 354,473 B, re-downloaded from the
release and sha256-matched against the local cut: `2aadf961...f2cc` on both sides.

Pre-publish gate: full `tools/check.py` re-run on the README-refresh commit (the eval commit
does not trip the pre-commit hook) - **523 passed / 12 skipped**. The root README was
refreshed to v0.6 facts and pushed before the tag cut: version line, patch size + BPS SHA-1
`725a8c5d...`, result SHA-1 `33f9a15e...` / crc32 `07307470`, 7,384 slot overrides / 103
pointer tables / 33 build stages / 215 text streams, and the gender-pill bullet aligned to
decision 14's settled rationale (shared panel tile, parked as cosmetic residual - the old
"not patchable art" wording predated the ruling).

The ROM itself is not a release asset (ruling: never share patched ROMs); the player patches
their own dump with any BPS patcher. The local build for testing:
`build/Hikaru no Go 2 (English).gba`, SHA-1 `33f9a15e1c587a58355250c5b404612a03fe4f68`,
CRC-32 `07307470`.

## Facts moved
- GitHub: v0.6 published 2026-12-11T11:20:56Z, Latest (v0.5, id 476332242, demoted); local
  tags fetched - `v0.1-alpha` ... `v0.6` all present.
- Commits: README refresh `8a08113` pushed to master before the release; this pass entry +
  status follow.