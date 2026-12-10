## Pass 110 (2026-12-10): v0.5 published - the GitHub release carries the BPS and the notes

Coordinator pass, no committed ROM bytes and no tool changes: v0.5 was built, gated and audited
(pre-release audit `0741c4b`), the tracked root `README.md` was refreshed to the v0.5 facts and
committed (`818a40f`) + pushed *before* the release was cut, and the user's go to publish - this
session's instruction to continue through to a complete and tested patch, the status having been
parked at "awaiting the user's go" - executed the standing release order. The release shape fixed
in pass 99 (a normal release, Latest, BPS-only asset, the notes as the body, no ROM image) was
replayed for v0.5, mirroring pass 106.

- **The ship was already proven.** The build `build/Hikaru no Go 2 (English).gba` sha1 `db22f86a…`
  is idempotent (slots.tsv is final, 32 gfx stages) and the BPS was re-cut self-verifying (base
  crc32 `04129A22` -> result crc32 `AF903AD2` = the build's). The cold-boot battery re-pinned
  **25/25** and the kana-ink gate is green over 43 shots; the full gate is **512 passed / 12
  skipped** (re-run on the README commit before the push). Boot is proven on mGBA - the Mesen smoke
  is a Linux-only AppImage and cannot run on this host (the runtime-split note in the status).
- **GitHub release `v0.5`** (id 476332242) on `github.com/gdubois/hikaru2`: not a pre-release, so
  it takes the Latest slot from v0.4. Name "Hikaru no Go 2 (GBA) English - v0.5 (2026-12-09)":
  the branding follows `created_at` (2026-12-09T22:24:15Z), but the release went live at
  `published_at` 2026-12-10T07:56:10Z. Unlike v0.3 and v0.4 (each created + published on one
  calendar day), v0.5's two moments straddle midnight UTC - hence this pass is dated 2026-12-10,
  the day it went live. Body = `dist/notes-v0.5.md` verbatim - the API readback is byte-identical
  (`cmp` against the file, 2747 B); single asset `Hikaru-no-Go-2-English.bps`, 354,191 B, sha256
  `d558d31be388e8e2e6b171bf1db6d8376721c99d1deca2818978167f88a2c359` - the API-side digest matches
  the local file. No ROM image uploaded, per the v0.2/v0.3/v0.4 precedent.
- **Tag `v0.5`** points at `6688dec0ece52f1975ac29280c78a305fc17e198` - the pass-109 commit whose
  build shipped - pinned with `gh release create --target`, the same way `v0.4` came to exist at
  its build commit (`git ls-remote --tags` is the truth for what is up).
- **Mechanics**: `gh` is authenticated on this host (account `gdubois`, `repo` scope), unlike pass
  106's REST + `git credential fill`. The two timestamps show the release was cut in stages that
  straddle midnight: the release object was created 2026-12-09T22:24:15Z, and the BPS asset was
  uploaded separately (2026-12-10T07:56:08Z) with the release flipped live the next morning
  (2026-12-10T07:56:10Z) - not in one `gh release create` carrying the BPS. The master push
  (`e5cc827..818a40f`) landed the build commit + the README on origin first, so the tag target
  existed server-side before the release was cut.
- **The tracked root `README.md` is no longer stale** (the status's "flagged, not done" item): it
  now reads v0.5, the current patch size + SHA-1, the result ROM SHA-1/crc32, a "Still Japanese, on
  purpose" section replacing the closed Known-issues list, and the 25-screen QA tour. Committed
  `818a40f` and pushed before the release; the live README on origin is byte-identical to local.
- `dist/` carries the published set: `Hikaru-no-Go-2-English.bps` (base crc32 `04129A22` -> result
  crc32 `AF903AD2`, result sha1 `db22f86a…`), `notes-v0.5.md`, `README.md`. `dist/` is gitignored -
  these are release artifacts, not repo files.

Verification: `GET /releases/latest` returns `v0.5` (prerelease false, draft false), body ==
`dist/notes-v0.5.md` (byte-identical), asset 354,191 B with the matching sha256 digest;
`git ls-remote --tags origin` shows `v0.5` at `6688dec…` beside `v0.1-alpha`, `v0.2`, `v0.3` and
`v0.4`; the live `README.md` on origin is byte-identical to the local file. The full gate is green
(512 passed / 12 skipped).