## Pass 106 (2026-12-08): v0.4 published - the GitHub release carries the BPS and the notes

Coordinator pass, no committed ROM bytes and no tool changes: round 4 (pass 105) was applied and
gated, the v0.4 ship ran clean, and the user's standing order to release was executed - the
release shape fixed in pass 99 (a normal release, Latest, BPS-only asset, the notes as the body,
no ROM image) was replayed for v0.4.

- **The ship ran clean on the round-4 build.** `build.py` reproduced
  `build/Hikaru no Go 2 (English).gba` sha1 `662414d8…` (32 gfx stages; slots.tsv is final, so
  the rebuild is idempotent) and re-cut the BPS. The cold-boot battery re-pinned **25/25** and the
  kana-ink gate is green over 39 shots; two diff footprints moved and were re-measured -
  `campaign_story` 1307 -> 2289 px (same bbox, the round-4 story text simply diverges further from
  JP) and `freeplay_resign` 22745 -> 1925 px (the old figure was a stale full-screen capture; the
  new tight dialog-box diff is the correct English resign dialog - a correction, not a regression).
  The Mesen smoke boots clean and the final frame has content. On device the rule-18 rewrite is
  proven: story slot `0x702EF0` ("With both of them gone,↓there's nobody left to play↓you.")
  renders in the engine's own layout buffer (`0x0202FA78`, the 64-record cap) with the player as
  "you" - the `①②` -> "you" conversion, on screen.
- **GitHub release `v0.4`** (id 473456733) on `github.com/gdubois/hikaru2`: not a pre-release, so
  it takes the Latest slot from v0.3. Name "Hikaru no Go 2 (GBA) English - v0.4 (2026-12-08)";
  body = `dist/notes-v0.4.md` verbatim (the API readback is byte-identical, 2682 B); single asset
  `Hikaru-no-Go-2-English.bps`, 353,704 B, sha256
  `14efe0d1c6e90458602925bc13e7f4f82acb2d57cdeae1e44efd362041652f2d` - the API-side digest
  matches the local file. No ROM image uploaded, per the v0.2/v0.3 precedent.
- **Tag `v0.4`** points at `8a3a977894feecc66429c0369ff0c06667e271c8` - the pass-105 commit whose
  build shipped - auto-created by the release API from `target_commitish`, exactly how `v0.2` and
  `v0.3` came to exist (`git ls-remote --tags` is the truth for what is up).
- **Mechanics**: no `gh` on this host; the release was cut through the GitHub REST API with the
  stored git credential (`git credential fill`; the token is never printed). Per the pass-104 trap
  note the upload went straight to the canonical `upload_url` host (`uploads.github.com`) as an
  octet-stream, and the notes were read back BOM-safe (`utf-8-sig`) so `body == notes` came out
  exact.
- `dist/` carries the published set: `Hikaru-no-Go-2-English.bps` (base crc32 `04129A22` ->
  result crc32 `B32C8436`, result sha1 `662414d8…`), `README.md` (refreshed: result SHA-1, the
  blank-default-name note, the pass count), `notes-v0.4.md`.

Verification: `GET /releases/latest` returns `v0.4` (prerelease false, draft false), body ==
`dist/notes-v0.4.md`, asset 353,704 B with the matching digest; `git ls-remote --tags origin`
shows `v0.4` at `8a3a977…` beside `v0.1-alpha`, `v0.2` and `v0.3`. The full gate is green
(511 passed / 12 skipped) and the re-pinned battery artifacts (`tools/qa_baseline.tsv`,
`tools/qa_kana.tsv`) ship in this commit.