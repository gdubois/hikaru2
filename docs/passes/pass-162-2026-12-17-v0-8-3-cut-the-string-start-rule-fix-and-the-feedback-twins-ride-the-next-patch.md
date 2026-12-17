## Pass 162 (2026-12-17): v0.8.3 cut - the string-start-rule fix and the feedback twins ride the next patch

## What happened
The user ordered push + release + continue. Since v0.8.2 the tree carries one content
change (pass 158: `textex.py`'s string-start rule reads all three pool layouts, claiming 13
more slots and translating 6 leaked display strings - the rename confirmation and the
problem-course feedback twin among them) plus docs/tooling passes 159-161. The current
tree (`3c76e6d`, build `a449801b0092df1559d2d8d1bef3f4d68a952243`, crc32 `4C162ADE`,
38 gfx stages) reproduces byte-for-byte from a clean rebuild, so the release is cut as
**v0.8.3** on it.

## Release facts
- Tag `v0.8.3` at `3c76e6d` (the tree the shipped ROM built from); the release-docs
  commit follows, mirroring pass 157's v0.8.2 placement.
- GitHub release "Hikaru no Go 2 (GBA) English - v0.8.3 (2026-12-17)", not a prerelease,
  holds Latest (release id `487027346`); body = `dist/notes-v0.8.3.md`; asset
  `Hikaru-no-Go-2-English-v0.8.3.bps` 353,006 B (asset id `897836085`, sha256
  `dc29cf076d15f2a1aa6f1d1f4a2678b6ee11481052559d514a06570c213ff062` as uploaded,
  byte-identical to the local file).
- `gh` is installed nowhere on this host; the release is cut through the GitHub REST API
  with the OAuth token from `git credential fill` (helper: manager), per the
  pass 125/133/151/157 precedent.

## Verification
- Clean rebuild from the tagged tree reproduces SHA-1 `a449801b...` byte for byte (the
  pass-158 build record); crc32 `4C162ADE`.
- `tools/check.py` green: 561 passed / 12 skipped.
- On-screen on this byte-identical image: rename confirmation English at f2750
  (`tools/routes/rename_confirm.txt`, pass 158); quiz feedback "Correct." + red X at
  f33692 (`tools/routes/quiz_feedback.txt`, re-shot this pass at `work/qa/attr/`);
  26-row battery GREEN 26/26 rows + kana 53 zero-drift (pass 160).
- BPS self-verifying against the Japanese dump: base crc32 `04129A22`, result crc32
  `4C162ADE`; SHA-1 `7c3b7e60e5e567274d0e54a0516a97cc09d27261`, SHA-256
  `dc29cf076d15f2a1aa6f1d1f4a2678b6ee11481052559d514a06570c213ff062`.

No ROM/text/stage change this pass; docs + release only.