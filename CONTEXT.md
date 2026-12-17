# CONTEXT — hikaru2 domain language

Pointers: `glossary.md` = in-game terms and names · `docs/decisions.md` = rulings ·
`docs/re/tool-seam.md` + `docs/re/seam.tsv` = tool placement verdicts · `docs/re/ramwp.md` =
watchpoint recipe · `docs/re/method.md` = RE method.

## Terms

- **battery** — the drawn-text regression gate: `tools/qa_shots.py` over `tools/qa_tour.py`'s
  `SCREENS`. Per row, one mGBA run per side shoots the same screen on the JP base ROM and the EN
  build - by screen name through the resolver, not a pinned frame - pixel-diffs them, compares
  against `tools/qa_baseline.tsv`. Coordinator-only. `--update-baseline` re-measures and rewrites
  the TSV.
- **route** — a key schedule (`tools/routes/*.txt`) driving a cold-boot emulator run through
  screens. Proven verdicts and frame maps live in its header prose; the schedule is the body.
- **screenkey** — the identity of one screen across builds: a hash of a declared VRAM window -
  whole VRAM minus the 0x400 palette, plus OAM (`tools/screenwin.py` declares them all), stored
  per ROM (`hash_jp`, `hash_en`) because JP and EN pixels differ. Not the tilemap cells: the
  engine uploads glyph tiles at runtime into the SAME indices on both ROMs (JP kana art vs EN
  latin art at one index), so the maps are identical JP-vs-EN and only the char data differs
  (measured 2026-12-17 on options: 28 diff blocks, every one char/art). Timing-agnostic: it
  survives frame-number drift, invalidates only on deliberate pixel change; stale char slots
  from the previous screen are identical on both sides of one route, so route-deterministic.
- **screen table** — `tools/screenkeys.tsv`: screen name → VRAM window + per-ROM hashes. The
  single pin of a screen's identity; routes and battery rows reference screens by name.
- **resolver** — the deepening inside `mgba_run.py`: scans frames until a screenkey holds and
  shoots (or reports) the resolved frame, replacing hand-maintained frame numbers in `--shot`.
- **repin** — `mgba_run --repin SCREEN ROUTE ROM ~FRAME`: after a deliberate pixel change, runs
  the route, hashes the declared window on that ROM, writes the row's hash column.