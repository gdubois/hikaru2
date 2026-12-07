## Pass 104 (2026-12-07): v0.3 published - the GitHub release carries the BPS and the notes

Coordinator pass, no ROM bytes and no tool changes: the user said publish, so the release shape
fixed in pass 99 (a normal release, Latest, BPS-only asset, the notes as the body, no ROM image)
was replayed for v0.3.

- **GitHub release `v0.3`** (id 471916931) on `github.com/gdubois/hikaru2`: not a pre-release, so
  it takes the Latest slot from v0.2. Name "Hikaru no Go 2 (GBA) English - v0.3 (2026-12-07)";
  body = `dist/notes-v0.3.md` verbatim (the API readback is byte-identical); single asset
  `Hikaru-no-Go-2-English.bps`, 357,887 B, sha256
  `7e857cbc8a2336384a145c89e39395c9cba7855f17488640672d0d59fad56edb` - the API-side digest
  matches the local file. No ROM image uploaded, per the v0.2 precedent.
- **Tag `v0.3`** points at `5382c8b0c15548edd4c9930366e6f4cb32074cec` - the pass-103 commit whose
  build shipped - auto-created by the release API from `target_commitish`, exactly how the `v0.2`
  tag came to exist (it, too, is absent from local clones; `git ls-remote --tags` is the truth for
  what is up).
- **Mechanics**: no `gh` on this host; the release was cut through the GitHub REST API with the
  stored git credential (`git credential fill`; the token is never printed). Trap paid for here:
  the `api.github.com` release-assets endpoint answers 404 for this token even right after a
  successful release POST - the canonical `upload_url` host (`uploads.github.com`) accepts the
  octet-stream upload. Next release: go straight to `upload_url`.
- `dist/` carries the published set: `Hikaru-no-Go-2-English.bps` (base crc32 `04129A22` ->
  result crc32 `7CD0D059`, result sha1 `9fddd0d6…`), `README.md` (refreshed), `notes-v0.3.md`.

Verification: `GET /releases/latest` returns `v0.3` (prerelease false, draft false), body ==
`dist/notes-v0.3.md`, asset 357,887 B with the matching digest; `git ls-remote --tags origin`
shows `v0.3` at `5382c8b…` beside `v0.1-alpha` and `v0.2`.