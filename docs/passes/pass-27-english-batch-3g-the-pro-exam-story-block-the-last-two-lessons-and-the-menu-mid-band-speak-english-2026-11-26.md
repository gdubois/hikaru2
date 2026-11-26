## Pass 27 - english batch 3g: the pro-exam story block, the last two lessons and the menu mid band speak English (2026-11-26)

### Scope

**766 `inline` rows appended to `text/EN/slots.tsv` - twenty-seven streams closed whole.**

The `71xxxx` pro-exam qualifier block (369 rows): `712190` (73), `714128` (59),
`715E10` (57), `717A7C` (60), `7193E8` (60), `71AC60` (60) - days 1-5 of the qualifier
and the pass/fail talks after it, the stream `71C678` (pass 22) preceded by this block.
The Hikaru-room / pro-exam finals leftovers: `7246A8` (46, Sai's farewell) and
`7234D4` (45, the finals-eve talk and the finals results report). The Ogata challenge
match: `74775C` (43). Story leftovers `75CD30` (38, the capture-course briefings
`1-01`-``1-14` and result lines) and `7616CC` (24, briefings `1-15`-`1-23` and their
result lines). The last two lesson streams: `7AD3C4` (85, lesson 1-5 石の生き死に) and
`7BA184` (44, lesson 2-4 ゲタ). The `6xxxxx` mid band (14 open streams, 72 rows):
the match-setup and link-cable messages (`6F07B4`, `6C759C`, `6F5AFC`, `6F19C4`),
the stone-menu destinations and one-kanji stone-type labels (`680F50`), the options
and file menus (`6FE8A8`, `6FA218`, `6C4E70`, `6CEFA0`, `6D707C`, `6D8190`, `6CE240`,
`6C6C50`) and the problem-course tutor's lines (`6DEAA0`). `687404`'s 35 kept-JP rows
stay as ruled in pass 21.

The overlay now holds **7,143 rows / 7,221 lines**. The file was rebuilt as
`git show HEAD:text/EN/slots.tsv` plus one append: **766 insertions / 0 deletions**
(`git diff --numstat`), every earlier row byte-identical, 0 duplicate slots.

Inline rows speak English now: **5,737 of 5,944** (207 left), counted as in pass 24.

### What the streams are (content read; no new route, no shot proof)

- **`712190`** qualifier day 1: nerves at the Ki-in, the 外来 (outsider) explanation,
  Akira is taking the qualifier too, the examiner's rules (5 days, 1 game a day, first
  to 3 wins), and the loud bearded **椿 = Tsubaki** (pool name Tsubaki Toshiro) who
  lost because he himself was the one worked up.
- **`714128`** day 2: Hikaru stiff and losing; Sai begs ① (branch: ① refuses / comes
  to Hikaru's house), one fun game loosens Hikaru up ("やっぱ碁はオモシレーな!").
- **`715E10`** day 3: Hikaru beats Fuku by 3.5 moku, the pair-chart chats, Nase's and
  Sumikoro's results talk. **`717A7C`** day 4: the pairing draw, Sai teases Waya about
  facing each other ("no mercy either way"), Tsubaki reaches 3 wins, Nase's resign win.
  **`7193E8`** day 5: Fuku's nerves about ①, Tsubaki's 不戦勝 free win ("The opposite!
  He is unlucky!" Sai), all friends through, Nase's warning about the round-robin.
  **`71AC60`**: after the qualifier - the 3-losses consolation and ①'s pass
  congratulations (Waya, Sai, Sumikoro's tsundere "It's a coincidence!"), then
  Morishita's end-of-day report rows reusing the shipped standings form
  (`④ wins, ⑤ losses - ③`).
- **`7246A8`**: **Sai's farewell** - "It is not I who am connected. Only Hikaru and ①",
  Torajiro 140 years ago, "a thousand years, two thousand, pile up this way" (the
  神の一手 = Move of the Gods wording reused). Then the celebratory games at Hikaru's
  and Akari's "Hikaru, you cheapskate!".
- **`7234D4`**: the finals-eve talk (science room → finals, "it was us who taught you
  Go"), Sai's "Pour everything you are onto the board", then the finals results
  report (pass / fail) with the `④勝⑤敗の③位` token rows.
- **`74775C`**: the Ogata-refereed challenge match (746290's table-setting pays off):
  Akira "I will no longer run from you", Ogata's verdict rows, the 彼/彼女 branch kept
  in parallel, and "I hope today's forfeit loss does not sway your result."
- **`75CD30`/`7616CC`**: the capture/connection course briefings `1-01`-`1-23` (the JP's
  own row count and width, ASCII ids like 3b/3f) and the result lines - all but six
  strings are the shipped problem-course family (`No W stones captured.`, `Captured 1W
  stone.`, `B stones cut,↓and then captured.`...).
- **`7AD3C4`**: lesson **1-5 石の生き死に** → title `1-5↓Alive/Dead` (10 cells, the
  plan-table `1-5.↓Alive or↓Dead` is the wider label): a stone left inside lives not,
  two eyes live, one eye dies, the fake eye (欠け眼, glossary wording) ends it.
- **`7BA184`**: lesson **2-4 ゲタ** → title `2-4↓Net`, following game 1's shipped term
  (g1 "4-2.Net"): direct atari lets the stones run, the net catches them.
- **Mid band**: the JP's own field rule - menu items fitted inside the stream's
  widest JP line (the shared menu field; e.g. `0x6CE248` 通信設定 is a 8-col row in a
  20-col field), the U+3000 indents kept byte-for-byte, and the 8 one-kanji
  stone-type labels `680F50` (布 戦 定 攻 守 眼 定 詰) fitted to their 2-column
  neighbours exactly like pass-14's one-kanji FX codes: `Fs Bt Js At Df Ey Js Ts`
  (fuseki/battle/joseki/attack/defense/eye/joseki/tsumego). The field on screen is
  the effect-editor's ~8-cell box (pass 14), so a later layout pass can restore
  words; the gate forbids it today.

### Budgets and the width gate

- Story streams (`712190 714128 715E10 717A7C 7193E8 71AC60 7246A8 7234D4 74775C`
  and `6DEAA0` - the tutor speaks in a story bubble): **26 cells** a line, 4 rows max.
- Lesson streams (`7AD3C4 7BA184`): **22 cells** a line, titles **10 cells** and the
  JP's own row count (incl. the `…↓ ↓ ↓ ↓Д石を打つ` → `ДPlay` variants).
- Problem-course briefings: the JP's own row count inside its own widest line;
  result rows 26 (the problem box; enwidth's inline figure).
- `tools/enwidth.py … --inline`: **0 over-budget** over `700000`-`7DFFFF` and over
  every mid-band slot this batch touched (the mid-band `inline` slots sit outside
  enwidth's inline surface table, so the draft builder self-checked each against the
  JP's own column budget - `work/batch3g/mk_draft3g.py`); `0-6DFFFF` stays at its
  **121 pre-existing flags**, none of them new.
- Control-token audit: every `①②③④⑤⑥△♪□○→◆─×＋＜＞～ДЕЁЗИВ` in a row matches the JP count
  (**0 flags** over 766 rows); `textins` writes all 7,143 rows cp932-clean (rc 0,
  this batch landing at `0xFE1C49`-`0xFF0550`).

### g1 and cross-batch reuse

- **g1 overlap: 2 strings**, both taken verbatim: `棋譜を保存しますか？` ->
  `Record this game?` (0x6C4E70) and `がーっはっはっはっは！` -> `Mwahahahaha!`
  (0x7145A4). **Note**: every other Tsubaki laugh in the patch renders がはは… as
  `Gwahahaha!` (pass 22 shipped form); g1's exact-string form `Mwahahahaha!` was
  kept for the one exactly-shared row per the style guide. If the controller prefers
  one laugh word for Tsubaki, that row is the odd one - a copy call, not a width call.
- **Cross-batch reuse: 118 rows / 55 unique JP strings** already had English
  somewhere in the patch and keep it verbatim: the lesson stock lines
  (`Quite right.`/`Quite so.`, `You can't play there.`, `Would you like to try↓again?`,
  `Well done.`, `Now let's practice.`, `Practice more?`, `Thank you for the game.`,
  `Incorrect.`), the problem-course result family (`No W stones captured.`,
  `Captured 1W stone.`, `Captured a big W↓group.`, `B stones cut,↓and then captured.`,
  `Half of them connected.`, `It turned into a kou.`, `You cut off the W.`,
  `A big W group was cut off.`, `W ground was cut.`), the standings form
  (`Shindou-kun↓④ wins, ⑤ losses - ③.`), and the link/save wording
  (`A link error occurred.`, `Please wait a moment.`, `Now then, please begin.`,
  `Good morning.`, `Let's begin.` per the glossary's お願いします ruling).

### Things the controller should look at

- **虎次郎 = Torajiro** (glossary row added): Sai's first host, named once in
  `0x724988`; the childhood name of Honinbo Shusaku. No furigana anywhere in the ROM.
- **外来 = outsider** (glossary row added) - the qualifier term for non-insei
  candidates; no g1 precedent.
- **Lesson 2-4 title `2-4↓Net`** follows game 1's term (`4-2.Net`); the body says
  "the net" throughout. The JP katakana ゲタ is the Go term; no "geta" in English copy.
- The `680F50` stone-type codes (`Fs Bt Js At Df Ey Js Ts`) are unreadable by design -
  they inherit pass-14's ruling for 2-column fields; the wider on-screen box makes
  words possible only after a layout pass.
- 椿/Tsubaki gets his full personality rows here (glossary name already shipped from
  the pool); his laugh keeps the shipped `Gwahahaha!` except the one g1-exact row.

### Remainder after batch 3g (inline left: 207 of 5,944, 20 streams)

- **low band `<0x100000`: 172 rows / 19 streams** - the match-result and match-setup
  fields (`%3d勝 %3d敗 %3d分`, `終局に同意しますか？`, `%s人勝ち抜き`...) the style guide
  leaves to the batch that reaches a result screen cold. (Pass 25's "187 / 19" counted
  with raw slot strings; the normalized count after 3g is 172 - the 15-row difference
  is leading-zero spellings like `0x011D1C` vs the shipped `0x11D1C`, which batch-1
  rows already cover. No open row was closed here except through `687404` untouched.)
- **`687404`: 35 rows kept JP by ruling** (digits, kanji counters, 洪秀英).
- Everything in `700000`-`7DFFFF` and the whole `6xxxxx` mid band now speaks English.

### Scratch

`work/batch3g/`: `mk_draft3g.py` (enumerator + exact-JP reuse + the story/lesson/
brief/menu self-checks and the token audit), `left_jp.txt` (the 766 open rows),
`en_*.tsv` (drafts for the NEW JP), `draft_*.tsv` (the output), `append.tsv`,
`base.tsv` (the HEAD snapshot), `textins.log`, `scratch.gba`.
