## Pass 83 (2026-11-29): a name past 10 characters blanks the plate - the roster names take rung 2

The in-match HUD, the options panel, the result panel and the saved-record card draw names through one
composer. The probe (recorded in `docs/re/engine-patches.md`) pinned the mechanism: the composer indexes
a 10-row plate-spec table at `0x086C2F00` with `row = 2*(cells-1)+plate` (plate 0 = top/human, 1 =
bottom/CPU) and `cells = ceil(bytes/2)`. The table holds cells 1..5 only, so a name past **10
characters** resolves to a neighbouring block with `cells = 0` and the plate silently draws nothing. JP
never trips it - its longest roster name is 5 glyphs (進藤ヒカル = 10 bytes).

- Four of the eight shipped roster names (table 6873E4) were over the cap, so four name plates read
  blank in English: `Hikaru Shindou` (14), `Yoshitaka Waya` (14), `Kosuke Ochi` (11), `Akira Touya`
  (11). `text/EN/slots.tsv` now carries ladder rung 2 for them - `Hikaru`, `Yoshitaka`, `Kosuke`,
  `Akira` - the rung already recorded for `Sumikoro` in the glossary `max` column; `Yuta Fukui`,
  `Asami Nase` and `Tatsuhiko` (9-10 chars) already fitted. Slots-only: no stage, no code.
- Proof pairs `work/gfx/p83/hudname/` (f5000/f6200 HUD, f7500 file-select card): the HUD top plate goes
  blank -> `Hikaru` beside JP 進藤ヒカル, and the card row's mid-glyph clip (`HIkaru`) -> `Hikaru`. JP
  frames unchanged.
- The plate bar is 53 px of BG art and the table's widest row is 5 cells, so 10 glyphs is the field's
  real width; the engine shapes that would raise it are recorded in `docs/re/engine-patches.md` and
  deliberately left unshipped. A player-typed name past 10 characters still blanks the plate - JP has
  the same limit (its name save clip is 13 B), so it stays an Open bug, not a stage.
- `tests/test_slots.py`'s overlay-hash pin moves with the file; the row count stays 7310.
