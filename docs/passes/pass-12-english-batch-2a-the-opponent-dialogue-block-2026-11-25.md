## Pass 12 - english batch 2a the opponent-dialogue block (2026-11-25)

### Scope
The block pass 10 left untranslated: the 33 opponent-dialogue tables named there
(`6B26A0 6B2EB0 6B37F0 6B4260 6B4BA0 6B53F0 6B5CC0 6B6570 6B6CE0 6B7450 6B7B90 6B8320
6BA730 6BAE70 6BB5C0 6BBD10 6BC440 6BCB60 6BCB74 6BCB78 6BD2C0 6BD2E4 6BD9E0 6BE1C0
6BE910 6BF7A0 6BFF10 6C0700 6C0E70 6C1580 6C15A8 6C15AC 6C1CA0`) plus the record
streams whose strings fall inside `0x6B26A0-0x6DE454` (`6D7774` schedule rows,
`6D7B28`, `6DE454`, `6DE47C`). **527 slot lines** appended to `text/EN/slots.tsv`
(each table's entry rows = the slot; the JP byte count says it). Batch 1's
match-result strings (`6C4518 6C6A90 6CF840 6D04xx 6D1C30` family, also numerically
in the range) stay untranslated per that ruling.

### Structure learned
- The 12 tables per opponent are WIN/LOSE/DRAW post-game lines grouped by opponent
  voice: 和谷 6B26A0, 福井 6B2EB0, 奈瀬 6B37F0, 越智 6B4260, 門脇 6B53F0, 洪秀英
  6B5CC0, 朝鮮研究生 6B6570, 伊角 6B7450, then the in-game move tables (0x6B8xxx =
  praise, 0x6BAxxx-0x6BFxxx = per-opponent mid-game chatter by game phase,
  0x6C0xxx = yose/endgame quips, 6C1CA0 = "I win"/resign trio).
- Tables `6BCB60` (5 win-gloat lines) and `6BCB74` (甘い!) are score-tag lookups,
  `6BCB78` the time-up/resignation exchange set. `6DE454` is the 0-10-point
  handicap intro, `6D7B28` the appointment/plans schedule screen (campaign events:
  "A plan with Waya", "Insei training", "To the Ki-in" ...), `6DE47C` the 10-point
  line reached from the record stream's string pool.
- Record stream `6D7774`: 161 "rec" rows, most entries are single control-byte
  stubs (`[01]`, `[02]`, `[03]` = engine arguments per text/CONTROL.md, and
  `0`/`H`/`` data) - not translatable text; only its in-block real strings got
  lines.

### Game-1 alignment (controller ruling 2026-11-25)
- Every block row cross-checked against `../hikaru/text/script.tsv` (the style
  authority). Its story lines carry a `Name「...」` speaker prefix in both the JP
  and EN columns; game-2's block slots are raw. With the prefix stripped, 10 block
  sentences occur verbatim in game 1 (resign/lose/end-of-game boilerplate):
  8 got game-1's wording **verbatim** (`...I lost.` x3, `...I resign.` x3,
  `Thank you very much.`, `Yeah that's it.`); 1 already matched
  (`0x6B7454` お願いします。 = `Let's begin.`).
- **Budget exception (the only one in the block)**: `0x6C1CD4` 終局だな。 (9 cols) -
  game-1 `Game ended.` measures 12 cols, past the slot budget; `Game ends` kept.
- `tools/g1align.py` (raw-exact checker, added by the controller): 7 shared strings
  over the whole overlay, 2 DIFFs - both batch-1 name-entry defaults (`Shindou
  Hikaru`/`Touya Akira` vs game-1's `Hikaru`/`Touya A`, truncations of game 1's own
  narrower fields); game-2's fields fit the full names, and the full-name ruling
  keeps them. Not block lines.

### Column-budget gate (new)
Dialogue boxes wrap on a per-slot JP column budget, so `tools/enwidth.py` measures
JP display columns per line (fullwidth = 2, halfwidth/ASCII/sprintf tokens = 1,
split at the 81AB line-break glyph) against each EN line, `text/` + `EN/` +
slots.tsv. `tests/test_enwidth.py` pins the math and asserts **0 over-budget lines
for the block's named tables**. The 71 flags enwidth prints inside the numeric
range alone are batch-1 lines that predate the gate, several proven on screen (the
nigiri and match-setup sets) - the block set is what the test names. Every line was
drafted to its per-line budget; 2 dozen mid-draft overruns were caught and
rewritten, not shipped. `--json` for machine use.

### Translation notes
- Names per the glossary (game-1 v0.3): Waya, Sumikoro, Ochi, Nase, Kadowaki,
  Fukui, Morishita(-sensei), Tsubaki; 洪秀英 and its schedule form "スヨンとの約束"
  stay Japanese (洪秀英 ruling); フク -> "Fuku" kept. 14 glossary rows added (8
  names + 5 terms + Fuku) from the pool table 6873E4 + these streams.
- Honorifics kept (-san/-sensei/-kun), JP name order. Register follows the voice
  tables' age tiers (child voices 福井/奈瀬 get short simple lines - the JP is).
- No sprintf tokens in this block. `①②` pictographs only in batch-1 nigiri lines
  (untouched). `♪`/`△`/`～` kept verbatim where JP has them.
- Left for a later batch: none inside the block - all 527 translatable slots filled.

### Verification
- `tools/enwidth.py`: 0 over-budget among the block's slots (test-gated on the
  named-table set, immune to batch-1's range-overlap lines).
- `tools/textins.py` full overlay -> `work/g2recon/batch2/scratch.gba`: all 765
  EN strings cp932-encoded with no unencodable char, all slot pointers valid;
  no duplicate slot keys (test-gated; the audit also flags dup slots).
- `tools/textex.py reassemble`: 114/114 streams byte-identical after the overlay.
- No on-screen proof: no cold route reaches dialogue screens yet (another agent
  is building it); gate = column audit + clean cp932 round-trip.

### Gotchas
- Edit-tool line-number anchoring on a large scratch TSV mangled lines twice
  (post-corruption snapshot numbering shifted). Repair = programmatic dedupe +
  diff against the wanted slot set for scratch data only; project files stay
  edit-tool territory. Lesson: for bulk-generated data rows, write whole files,
  don't patch line ranges.
- The block's record streams hide real strings among single-control-byte entry
  rows; entry-row `hex` column shows them (`[01]` etc.) - filter by the hex column
  having real glyphs, or just take every entry row and skip stubs when translating.
- pass-log entries must start with `## Pass NN - <sluggish lower-case title>
  (date)` (`splitstatus.py --check`), sub-sections `###` - the earlier pass files
  are the template.
