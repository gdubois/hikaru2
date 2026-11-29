## Pass 77 (2026-11-29): the numeral composer lives at 0x34374; the card's name rows are blank

## Done

- **The numeral pool's consumer is found** (the `NumeralConsumer` slice, the last open
  question from pass 76). A whole-ROM `0x08000000|off` scan for the numeral string area
  `0x812B8-0x81380` gives 43 hits and **one** real pointer table: the inline pool block
  `0x687594-0x6875F4` (`tools/txtmap` stream `687404`). Its two blocks are read by literals
  inside one routine - `0x343AC -> 0x08687594` (mode 0, the full-width digits `０-９`) and
  `0x343CC -> 0x086875C0` (mode 1, the kanji `〇 一..九 十 百 千`). That routine,
  **the numeric composer at ROM `0x34374` (Thumb)**, has 22 `bl` sites; the two that build the
  file-select card are `0x2DF94..0x2E192` (`%s路盤` at `0x2E0A8`) and `0x32A10`'s routine
  (`データ%s` at `0x0818E8`).
- **On-screen proof, one shot**: marker rows on `0x687594-0x6875F4` over
  `tools/routes/freeplay_quit.txt` f7500 - `九路盤/５目半/互先/1手` becomes
  `iI路盤/5F目半/互先/1手`; diff bbox `(85,98)-(95,119)`, composed strings in EWRAM at
  `0x29E8C` (`九路盤`) and `0x29EFC` (`５目半`). So the card's board size, komi and save-slot
  labels are composer output, exactly as pass 76 claimed from the sweep.
- **The `1手` counter is a different path**: `bl 0x807b025` (sprintf) plus the inline
  signed-number table at `0x080CD8`, code `0x16F40-0x16FAF`, which also owns `＋コミ%s`.
  That is why the marker run left `1手` untouched.
- **Verdicts applied to `docs/re/jp-backlog.tsv` (14 rows)**: `一..九` (`0x6875C4-E4`) and `十`
  (`0x6875EC`) = shipped, with the composer cited (`十` is the *tens place* of 十三/十九, the
  13/19-stone handicap, so the shipped `1` + pass-69 shortcut composes `1`+`3` = `13` - the
  shortcut stands); `〇` stays JP (never rendered: komi 0 uses コミなし); `百`/`千` stay JP
  (no reachable field reaches 100: board <= 19, komi <= 10, save slot <= 5); the `０-９` block
  keeps `leave:full-width digit`, now with the consumer named. `0x6875BC`/`0x6875E8` are not
  backlog rows - both point at the two-space filler.
- **Two probes promoted** (rule: promote any helper used twice): `tools/ptrscan.py`
  (ROM-wide pointer hits into a string range, table-run vs inline) and `tools/blscan.py`
  (Thumb `bl` sites with the `movs rN,#imm` argument each site passes; capstone).
  `tools/disasm.py` already covers thumb disassembly, so the slice's `thumbdis.py` was not
  copied.

## Findings

- **Battery re-pinned at 23 rows on build `ccd0ad30…`** (pass 76's badge + pill stages). Eight
  footprints moved, all explained: `name_entry`/`name_entry_female` +281/+281 px (blanked mode
  pill + `HIKARU` default + the A-Z keyboard), `confirm_dialog` 4169 -> 7042 px (the confirm
  line is now Latin: `Name: HIKARU-kun. Is that OK?`), `rankrec` 5592 -> 5812 (Western-order
  names), `campaign_story` +38, `freeplay_game` 341 -> 608 and `freeplay_menu` 4970 -> 5237
  (longer dialogue/description lines reach y158), `campaign_tutorial` 10046 -> 9779.
- `campaign_tutorial` **shrank** by 267 px. Not a Japanese reappearance: every layer that could
  put JP back is pinned on its own (stage TSVs byte-pinned by their tests, the overlay row set
  is additions-only and `textex reassemble` is byte-exact, the engine stages are untouched), so
  the move is glyph-shape overlap - pass 74's pill centring plus passes 75/76's blanking put EN
  ink where JP ink was. Recorded by the re-pin; the playtest decides if it matters.
- **A real bug surfaced by the new `freeplay_badge` row** (`work/qa/shots/freeplay_badge_pair.png`,
  f7500): JP's saved card reads `進藤ヒカル ● 0 / コナミ ○ 0`; the EN card shows the stone
  markers and the `0 0` scores but **no names at all**. So the default player/opponent names are
  blank on the file-select card even though pass 75's `HIKARU` default renders on the
  rank-records panel. Not caused by pass 75's two code-pool rows alone: the card reads the
  match/save struct's name buffer, and how that buffer gets its default in EN is unproven.
  Filed as an Open bug; the `CardName` slice owns it.
- The card's unit labels ride the same composer: `路盤` and `手` ship as empty rows, so EN reads
  `9` next to the grid icon and `1` next to the move icon (JP `九路盤`, `1手`). The icons are the
  labels; accepted.

## Not checked

- The link-cable (通信対局) and スチールマッチ screens: their module strings sit right after the
  numerals in the pool, so some of the 22 call sites belong there; untestable single-instance.
- The sibling pools `0x687788` / `0x688078` - other composers, none proven reachable (patching
  `0x687788` produced no pixel diff anywhere tested); their backlog rows still say
  `leave:full-width digit`.
