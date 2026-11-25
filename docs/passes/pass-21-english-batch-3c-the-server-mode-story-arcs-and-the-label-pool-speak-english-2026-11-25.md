## Pass 21 - english batch 3c: the server-mode story arcs and the label pool speak English (2026-11-25)

### Scope

**1,016 `inline` rows appended to `text/EN/slots.tsv` (the overlay now holds 3,909
rows / 3,987 lines): streams `72EA24` (532/532), `748CB8` (411/411 left) and
`687404`** - the label pool, closed as 73 translated + 35 kept-JP by ruling. The file
was rebuilt as `git show HEAD:text/EN/slots.tsv` + one append: **1,016 rows added**;
the only line the diff deletes is the old last row (`0x6CE240 NEW GAME`)
re-terminated with the newline the append needs. Every earlier row is byte-identical.

Inline rows speak English now: **2,503 of 5,944** (3,441 left).

### What the two streams are (content read; no new route, no shot proof)

Neither screen has a route yet - they are the surviving-server / server-mode arcs
pass 18 flagged as needing their own cold route. The text says what they hold:

- **`72EA24`** (`0x72EA24`-`0x73B83C`, 532 rows): the encounter block around the
  player's routine. Hikaru's birthday branch (sushi, "not the conveyor-belt kind",
  the hamburger repeat and the three food-reward variants), the Nihon Ki-in tour
  (lobby and shop, the exam hall, the press room), Go-parlor "special training"
  invitations, and the pro-exam talk (予選 done, 本戦 next month). Speakers named in
  the JP: 進藤, 和谷, 伊角, 福井, 奈瀬, 越智, 塔矢; ① (`0x8740`) is the player-name
  token throughout.
- **`748CB8`** (`0x748CB8`-`0x7543F0`, 432 rows): the ホン・スヨン arc. Waya takes ①
  to the Go parlor and introduces the Korean 研究生; Sai and Hikaru translate
  badly ("that is completely Japanese"), the match runs, and the loser's tantrum
  closes it ("I'll never forget... Shindou, and you..."). Plus Ki-in events
  (11 pro-exam mentions), 伊角/和谷/佐為/あかり chatter.
- Surface: both streams read as story-bubble lines - JP segments run to **34 cols**
  (17 kana) with `↓` hard breaks (308 / 241 of them), totals to 88 cols. That is
  pass 18's 26-cell story bubble; every English line here fits 26 cells. Nothing in
  the JP line shapes implies a different surface. No `v`-only micro-rows (the way
  menu and lesson rows look), so no lesson/box rows in these two files.

### `687404`: the label pool, closed by decision

114 inline slots: 6 shipped in batch 1, **73 translated here**, **35 kept Japanese**
(no overlay line at all - the engine keeps drawing the JP):

| rows | decision |
|---|---|
| staff credits `0x687418`-`0x687424` | romanised - 本田敏則 `Honda Toshinori`, 冴木光二 `Saeki Koji`, 飯島良 `Iijima Ryo`, 真柴充 `Makishiba Mitsuru`. Controller override of decisions.md #11 (credits stay JP) for this pool; glossary rows added, marked game-2-only. |
| course labels `0x688078`-`0x688084` | `EASY/NORMAL/HARD/EXTRA COURSE` (the JP is already half Latin: `EASY コース`). |
| course problem labels `0x687998`-`0x6879A4` | 勝負手 `Gamble`, ツギ `Join`, 石取り `Seize`, 最良 `Best` - short words, the field is unmeasured. |
| four guardians + Kirin `0x6879A8`-`0x6879B8` | `Genbu / Seiryu / Suzaku / Byakko / Kirin`, the same romanisation the 10-column BG effect names use (glossary). |
| the 石 collection `0x687A98`-`0x687B74` (59 labels) | one word per stone, 石 dropped (炎石 `Fire`, 竹石 `Bamboo`, 水晶石 `Crystal`, 雷神石 `Raijin`, 秀策石 `Jussaku`, ヒカル石 `Hikaru`...). The JP's leading-space family indent is kept where the word still fits the JP field, trimmed where it would not. `0x687B74` はずす `Remove`. |
| digits and counters, 34 rows | **kept JP**: ０-９ `0x687594`-`0x6875B8`, 〇 `0x6875C0`, 一-九 `0x6875C4`-`0x6875E4`, 十/百/千 `0x6875EC`-`0x6875F4`, the indented run `' ０'`-`' ９'` `0x687788`-`0x6877AC` and `'１０'` `0x6877B0`. Alignment/metrics tokens, not UI copy. |
| `0x687408` 洪秀英 | kept JP (decisions.md #11; ruling unchanged). |
| 男の子/女の子, くん/さん | already shipped in batch 1 (`Boy`/`Girl` at `0x687410`/`0x687414`, `' kun'`/`' san'` at `0x687428`/`0x68742C`), so the gender/honorific rulings needed no new rows. |

Things the controller should look at:

- **Batch 1 shipped `Boy`/`Girl` at `0x687410`/`0x687414`, but the ruling says
  `BOY`/`GIRL`** - the pool has both casings (`0x6874B0 Girl`/`0x6874D0 BOY`,
  `0x687C08 BOY`/`0x687C0C GIRL` from batch 1/2b). Not touched here: they are
  shipped rows, not this batch's. Pick one casing in a one-line follow-up.
- **The ROM spells 洪秀英 as `ホン・スヨン`** (`0x74924C`, "this is ホン・スヨン, a
  Korean insei, from their Ki-in"). That is the reading evidence for romanising the
  name once the keep-JP ruling lifts. The katakana is kept inside the English line,
  in step with the two existing rows that avoid the name ("This Korean here",
  "A Korean insei").
- Low-confidence romanisations (no furigana anywhere in the ROM): the four staff
  names, `Naruto` (鳴門石 - the strait and its whirlpool; `Whirlpool` is 1 col over
  the JP field), `Jussaku` (秀策 = Ku Jussaku).
- `0x687AD4` 豪雨石 is `Rain`, not `Storm`, so it does not collide with `0x687B08`
  雷石 `Storm`. The duplicate `Genbu`/`Seiryu`/`Suzaku`/`Byakko` labels are the JP's
  own duplication (guardian names at `0x6879A8`+, the same five as stones at
  `0x687AC0`+).

### Gates

- `tools/enwidth.py <range> --inline`: `700000-7DFFFF` **0 over-budget**;
  `687404-688084` **3**, all pre-existing batch-1 mode labels (`0x6875F8`
  PRACTICE GAME, `0x6875FC` PRO EXAM QUALIFIER, `0x687600` PRO EXAM FINAL) - same 3
  before and after this batch; `0-6DFFFF` **121 before, 121 after**.
- A stricter self-check (the pool's label fields are unmeasured, so compare EN
  against the JP's own column count): **11 advisory flags** - the 4 staff names,
  the 5 guardian names, `Camellia` (8 vs 6), `Sumikoro` (8 vs 7). Same class as the
  batch-1 mode labels, which ship 3-6 cols over their JP string: the pool fields are
  wider than the JP text in them.
- g1: exactly **1** of the 1,016 JP strings appears verbatim in
  `../hikaru/text/script.tsv` (`負けちゃった。` -> `I lost.`, `0x73A868`) and the
  wording matches game 1 - **0 deviations**. `tools/g1align.py`: 12 shared JP
  strings, 2 differ = the two sanctioned full-name rows (unchanged from pass 20).
- `tools/textins.py` onto a scratch ROM (`work/batch3c/scratch.gba`): **rc 0**, no
  warnings. Overlay audit: 3,909 rows, 0 duplicate slots, 0 cp932-encodable problems.
- Control-token audit over all 1,016 rows: ①② name tokens, arrows/circles and the
  digit set appear in EN the same number of times as in JP - **0 problems**. Shipped
  conventions kept (no `ー`/`~` in English - game 1's shipped rows plain-render
  prolongation as letters).
- `tools/check.py`: 93 passed, 12 skipped.

### Draft pipeline (kept, reusable)

`work/batch3c/`: `kept68.txt` (the 35 keep-JP slots), `en_{68,72a-d,74a-c}.tsv`
(889 slot-keyed EN fragments - first occurrence of each JP), `mk_draft.py` (expands
duplicate JP strings inside each stream into `draft_{72EA24,748CB8,687404}.tsv`,
1,016 rows, and self-checks the 26-cell and JP-column budgets). Same shape as
`work/batch3b/` from pass 20.

### Remainder for batch 4 (inline left: 3,441 of 5,944, 84 stream files)

`73C808` 329, `754EC4` 322, `71C678` 237, `729BA0` 191, `7258A0` 171, `7C6284` 133,
`7D46B4` 113, `7B24C4` 94, `7CDE94` 94, `7D0FB4` 90, `7AAD40` 89, `7AD3C4` 85,
`7C3384` 79, `746290` 76, `712190` 73, `7447C8` 69, `7CA994` 68, `7B03A4` 66,
`7B81A4` 64, `7B5A44` 63, `717A7C`/`7193E8` 60 each, `71AC60` 60, `714128` 59,
`715E10`/`7BC694` 57 each - then 59 smaller files (≤ 57 rows each), per
`work/batch3b/remainder.py`.

Streams fully closed so far: `7808E0` (pass 20), `702B48`, `704C7C`, `72EA24`,
`748CB8`, `687404`.
