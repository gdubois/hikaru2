## Pass 75 (2026-11-28): the default name ships as HIKARU, short-form slot addresses bite

### Scope
The rank-rec panel (`tools/routes/rankrec.txt`) was the one battery screen still showing
garbage: the right-hand stat block read `HOLOOO / HOLD / 0 0` and the player-name strip
read kana (`コナミ`). Both are engine text, so the fix belongs in the overlay, not in art.

### What was done
- Two code-pool pointer tables that extraction had missed: `0x0245CC` and `0x0254E8`, each
  one slot, both pointing at the string `コナミ` at `0x08128C` - the *default player name*.
  Added to `docs/re/text-tables.tsv` (now 103 tables); `tools/textex.py extract` re-ran clean:
  **215/215 streams byte-identical**, 0 write problems, 0 hull holes, 0 unaccounted pad bytes.
  Corpus pins in `tests/test_textex.py` moved to 1106 pointer slots / 1094 distinct strings /
  37644 claimed bytes.
- EN rows for both name slots -> `HIKARU` (ruling 18: Latin-only user entry, coordinator
  picks the name). Proof: `tools/textins.py` scratch ROM + rankrec shot at f2450 - the name
  strip reads `HIKARU`, and the stat block reads `RANK 0` with `W/L/D` counters.
- The counter labels turned out to be **already translated**, under legacy short-form slot
  addresses in `text/EN/slots.tsv` (`0x2E018`, `0x1BA74`, ... rows 44-50): 位 = `#%2d`,
  分 = `D%2d`. My first pass keyed an inventory on the exact 6-digit spelling, missed them
  and appended 9 duplicate rows. The gates caught it - `tools/enwidth.py` reports
  `duplicate slot (also: 'D%2d')`, `tests/test_enwidth.py::test_no_duplicate_slots` fails,
  and the width lint flagged my `W%2d L%2d No.%2d` as 16 cells in a 15-cell field.
  Duplicates removed; `tests/test_slots.py::test_overlay_parse_snapshot` re-pinned to
  7298 rows / sha `7e3fdd07…`.
- New tool `tools/jp_backlog.py` regenerates `docs/re/jp-backlog.tsv` with addresses compared
  as **ints**, so the short-form rows count as done; verdicts already recorded in the file
  survive the regeneration.
- Dispatched: the engine-text copy slice (`0x00D3CC/0x00DD80/0x00DBC4` link errors, the
  end-game confirm `0x011D1C/0x011D20`, the 4-slot file-full box `0x035D6C-0x035D78`,
  `0x687408 洪秀英` -> glossary name) and the records/match-HUD counter pair
  (`0x01BA9C 0x01CC60 0x02DC8C 0x02E014`).

### Left open here
No rebuild and no battery run: two text agents are writing `text/EN/slots.tsv` right now, and
the shipped build (2026-11-26) predates every text row added today - the name fix and the
counters stay invisible until the next `build.py`, which is the coordinator's.

### Trap to remember
`text/EN/slots.tsv` mixes `0x02E018` and `0x2E018` spellings. Any "is this slot translated?"
check must normalise to int first (`tools/slots.read_slots` already returns ints) - a string
key silently reports translated strings as missing, and the result is a duplicate row that
only the enwidth gate catches.

### Same pass: the engine-text backlog slice (dispatched)
- Of 117 backlog rows exactly **one** needed a new EN row: `0x687408 洪秀英` -> **Suyong
  Hong** - VIZ's own English edition prints that spelling (Vol. 9 blurb), it matches the
  ROM's furigana ホン・スヨン (`0x74924C`) and it is Western order (rules 2). A glossary
  row was added and pass 21's keep-JP verdict for that row is reversed; the pool sibling
  is `0x687404` 椿俊郎 -> `Toshiro Tsubaki`.
- 12 rows verified as **already shipped** under short-form addresses (the link errors, the
  END-game confirm pair, the 4-slot file-full box, `was not found.`,
  `Name: %s%s.↓Is that OK?`); `%s`/`%2d`-only rows are `noop-format`; separators, digits,
  numerals, the keyboard grids and the 0x6D04DC-group (jp already English) are `leave:`d.
- Proven on a scratch ROM: name confirm f1010 reads `Name: HIKARU-kun. / Is that OK?`;
  the END-game menu line f6300 reads `Ask the rival to agree to END GAME.`
- New route `tools/routes/freeplay_endgame.txt` (the END-GAME family: SELECT -> END GAME
  after 40 sweep moves). Single-player never shows the Yes/No pair, so `0x011D1C/0x011D20`
  stay unproven by design - link/2P-only, and one mGBA instance cannot run a link game.
- Verify on the next real build: on a text-only scratch ROM the name-entry keyboard still
  boots the kana page and the 男/女 buttons show kanji. Expected (no engine/gfx stages in
  that ROM) - the battery must confirm ruling 23 holds on the built ROM.
