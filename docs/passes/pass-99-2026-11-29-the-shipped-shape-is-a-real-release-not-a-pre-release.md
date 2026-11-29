## Pass 99 (2026-11-29): The shipped shape is a real release, not a pre-release

Coordinator pass, no ROM bytes: the release chain the user approved.

- `git pull --rebase origin master` first: the user had edited `README.md` on GitHub (the credit
  line), so `origin/master` carried a commit this clone did not have. Rebased the 34 local commits
  over it, clean.
- Credit line corrected in both repos to the model actually used: **"The translation was made with
  extensive AI assistance (Qwen-3.8-Flash-Next)."** (`README.md` last line; the earlier text said
  Claude by Anthropic, which is not used at all.) `grep -n "AI assistance" README.md` in both repos
  is the check.
- Published `v0.2` on `github.com/gdubois/hikaru2`: a **normal release** (Latest), not a pre-release -
  the user's call, deliberately 0.x and not 1.0. Asset `dist/Hikaru-no-Go-2-English.bps` 356,271 B
  (base crc32 `04129A22` -> result crc32 `12477BBA`), body `dist/notes-v0.2-alpha.md` retitled
  "Hikaru no Go 2 (GBA) English - v0.2 (2026-11-29)". The `v0.2-alpha` pre-release cut minutes
  earlier was deleted with its tag; `v0.1-alpha` (2026-11-28) stays as the old preview. No ROM image
  uploaded.
- Game 1 published the same day as `v0.4.2-gfx-addendum` with the 69,484 B addendum
  (`../hikaru/docs/passes/pass-84-*.md` records the stage work and the re-cut). Pass 98's note here
  that game 1's addendum is 219,553 B was the **wrong-base cut** (against the bare JP dump instead of
  the v0.3-text image) - it self-verifies and is still wrong; the `bps.py make` base argument is the
  release contract.
