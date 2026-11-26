## Pass 25 - english batch 3f: the lesson band and the Go-lecture block speak English (2026-11-26)

### Scope

**784 `inline` rows appended to `text/EN/slots.tsv` - thirty streams closed whole.**

Ten named streams (721 rows): `7D0FB4` (90/90), `7AAD40` (89/89), `7C3384` (79/79),
`7CA994` (68/68), `7B03A4` (66/66), `7B81A4` (64/64), `7B5A44` (63/63), `7BC694` (57/57),
`746290` (76/76), `7447C8` (69/69).

Twenty small streams (63 rows): the eighteen problem-course streams carrying briefings
`1-24`-`1-30` and `2-01`-`2-30` (`7648E4` 3, `765D34` 5, `766A34` 5, `767980` 13, `769704` 5,
`76B300` 1, `76BF18` 1, `76CEF0` 1, `76DA94` 1, `76E3F8` 3, `76FD50` 1, `77060C` 1, `770F98` 3,
`772708` 6, `774370` 1, `774B78` 1, `776888` 2, `777AA8` 3 = 56 rows) and the two title-only
streams `7BEC80` (4) / `7C0A10` (3). `2-24`/`2-25` were already shipped from batch 2b
(`0x774D20`/`0x775990`), so those two streams appear in this set with only their tails left.

The overlay now holds **6,377 rows / 6,455 lines**. The file was rebuilt as
`git show HEAD:text/EN/slots.tsv` plus one append: **784 insertions / 0 deletions**
(`git diff --numstat`), every earlier row byte-identical, 0 duplicate slots.

Inline rows speak English now: **4,956 of 5,944** (988 left), counted as in pass 24
(`inline` rows in `text/*.tsv` whose slot is overlaid).

### What the thirty streams are (content read; no new route, no shot proof)

Still no route reaches these screens; the gates are enwidth-inline, the g1 grep and the
cp932 `textins` build.

- **`7AAD40`** (lesson **1-4 勝敗の決まり方**, 89 rows): who wins - territory, intersections
  counted one by one, 36 vs 27 moku, `目` named as the counting unit, then the practice
  drills and the agehama rule (prisoners fill the enemy's ground, 21 vs 22 moku becomes a
  2-moku win), ending on the summary. The three answer labels of the who-wins quiz are the
  shipped trio `B` / `W` / `Tie (draw)`.
- **`7B03A4`** (lesson **1-6 コウ・セキ**, 66 rows): the ko fight step by step - the
  capture, the illegal immediate recapture, the ko threat (`コウダテ`), the exchange, black
  winning the ko - then seki: neither side can play first, both groups live, the shape is
  left alone in a real game.
- **`7B5A44`** (lesson **2-2 シチョウ**, 63 rows): the ladder - atari after atari, driving
  the stones to the edge; the failure when the atari breaks; the ladder breaker (`w□`).
- **`7B81A4`** (lesson **2-3 ウッテガエシ**, 64 rows): the snapback - give one stone, then
  take the group that captures it; two practice positions.
- **`7BC694`** (lesson **2-5 生きるための技術**, 57 rows): living - two eyes, the 1-moku
  pairs, straight lines versus squares for 4 moku, 4-6 moku ground and its special cases.
- **`7BEC80`** / **`7C0A10`** (2-6 title strips only, 4 + 3 rows): the `２－６↓死活↓取る技術`
  title rows repeated through the lesson's drills; they take the shipped `2-6↓Life↓Capture`
  form from `0x7BEC18`.
- **`7C3384`** (lesson **3-1 布石の打ち方（定石）**, 79 rows): the opening - corners first,
  the third and fourth lines, the joseki contact play (`B1` one space off, `B3` blocking).
- **`7CA994`** (lesson **3-3 中盤の打ち方**, 68 rows): the middlegame - the centre is the
  hard place to make ground, running attacks, the two sides of an open centre.
- **`7D0FB4`** (lesson **3-5 終盤の打ち方**, 90 rows): the endgame - yose, the moku a
  follow-up move loses, sente/gote order of the big endgame points.
- **`746290`** (76 rows): the **囲碁講座コーナー** (the Go lectures, glossary row 65): the
  programme board with its `＜＞` announcement rows, Touya Akira 2-dan finishing a lecture,
  then Ashihara 4-dan's turn, then 緒方 (Ogata) arriving late and challenging ① for the
  1st of next month - the date that is the pro-exam's first day - and setting the table at
  the usual Go parlor. The `①` token count is preserved through the 58 rows of that block.
- **`7447C8`** (69 rows): Waya teasing Hikaru about Ochi, the announcement of the
  Go Festival, Sai begging to be taken along (the crying rows), then Ogata meeting Shindou
  at the Ki-in and telling him Akira will be at the Festival. The 746290 `彼`/`彼女`
  branch rows (the player's rival is male or female) are translated in parallel.

### Budgets and the width gate

- Story streams (`746290`, `7447C8`): **26 cells** a line. Lesson screens (the ten
  lesson streams): **22 cells** a line - the same surface as the `0x7A6AB4`/`0x7A8AA4`
  lessons; `tools/enwidth.py` only lists `0x7A5844`-`0x7A9FFF`, so the batch self-checks at
  22 in `work/batch3f/mk_draft3f.py`.
- Lesson **title** rows (`１－４`, `２－２`, `２－６`, ...): **10 cells a line and the JP's own
  row count**, with the ASCII id the shipped `2-1`/`2-6` titles use. Every title row keeps
  its JP row count exactly, including the `…↓ ↓ ↓ ↓Д石を打つ` drill variants (`ДPlay`).
- Problem-course **briefing** rows (`１－２４↓…`, 1-24 to 2-30): the JP's own row count and
  every line inside the JP's own widest line (12-14 cols), as batch 3b did for `7808E0`; the
  id is ASCII (`1-24↓…`) like the shipped `0x774D20` `2-24↓Yose it out…`.
- Body rows at most 4 lines; `reflow` breaks over-budget lines at a space; rows whose JP
  starts with the JP's U+3000 indent keep that indent (the lecture-board label rows).
- `tools/enwidth.py … --inline` is **0 over-budget** on each of the eleven ranges this batch
  touches and over the whole `700000`-`7DFFFF`; `0-6DFFFF` stays at its 121 pre-existing flags.
- Control-token audit: every `①②③④⑤⑥△♪□○→◆─×＋＜＞～ДЕЁЗИВ` in a row matches the JP count
  (**0 flags** over 784 rows); `textins` writes all 6,377 rows cp932-clean (rc 0, this batch
  landing at `0xFE1C24`-`0xFE9737`).

### g1 and cross-batch reuse

- **g1 overlap: 3 strings** (`黒` -> `B`, `白` -> `W`, `正解です。` -> `Correct.`), all three
  taken verbatim from the wording already shipped in game 2. `tools/g1align.py` still reports
  12 shared strings / 2 sanctioned name-row differences - unchanged by this batch.
- **Cross-batch reuse: 65 rows / 28 unique JP strings** already had English somewhere in the
  patch and keep it verbatim. The lesson-screen stock lines are the bulk:
  `Quite right.` / `Quite so.` / `You can't play there.` / `Now let's practice.` /
  `Would you like to try↓again?` / `To sum up.` / `Incorrect.` / `Correct.` /
  `This becomes B↓territory.` / `Tie (draw)` / `B` / `W`, plus the problem-course capture
  family (`No W stones captured.`, `Captured 1W stone.`, `Captured a big W group.`,
  `W territory shrank some.`) and whole lesson sentences that an earlier lesson band shipped
  already (`We explain the↓"ladder", a famous↓technique for taking↓stones.`).

### Things the controller should look at

- **Two new names**: 緒方 = **Ogata** (the 9-dan; no furigana in the ROM, the manga's
  緒方精次 = Ogata Seiji) and 芦原弘幸 = **Ashihara Hiroyuki** (a real pro, named only in
  `0x746360`). Both are in `glossary.md` marked unverified.
- **Ogata's laugh is now written two ways**: this batch uses `Kukuku.` (the shipped
  `0x71C944` form); batch 3e's `0x74AC7C`/`0x74CF0C` rows read `Ku ku ku.`. A sweep that
  picks one form is a copy call, not a width call.
- Lesson title glosses: 2-3's JP is `ウッテガエシ` with the `（追い落とし）` gloss, rendered
  `2-3↓Snapback↓(Trap)`; 3-1's third row is `（定石）` not the fuseki word, hence
  `3-1↓Opening↓(Joseki)`; 2-5's `生きる↓ための技術` became `2-5↓Living↓Technique`;
  1-6 writes the nakaguro (`コウ・セキ`) so it reads `1-6↓Kou / Seki` like the plan table.
- `0x746290`'s scene-label rows (`　　　　囲碁講座コーナー`) and the `＜…＞` announcement rows
  keep the JP's own U+3000 indents and full-width brackets, as pass 21 ruled for the
  sign-like rows inside story streams.

### Remainder for batch 3g (inline left: 988 of 5,944, 47 open streams)

By block (rows / streams):

- `71xxxx` story block: **369 / 6** - `712190` 73, `717A7C` 60, `7193E8` 60, `71AC60` 60,
  `714128` 59, `715E10` 57 (the pro-exam finals' inside-① block pass 21 flagged).
- low band `<0x100000`: **187 / 19** - `02DC8C` 30, `011D1C` 30, `019B00` 28, `0357E0` 26,
  `016EF4` 23, `031768` 8, `018AEC` 8, `029D28` 7, plus eleven 1-4-row streams. These are
  the match-result and match-setup fields (`%3d勝 %3d敗 %3d分`, `終局に同意しますか？`,
  `%s人勝ち抜き`) the style guide leaves to a batch that reaches a result screen cold.
- lesson band: **129 / 2** - `7AD3C4` 85 (lesson 1-5 石の生き死に - the last unstarted
  lesson) and `7BA184` 44 (the 2-x drill tails).
- `6xxxxx` mid band: **107 / 15** - `6F5AFC` 10, `6F07B4` 10, `6F19C4` 8, `6C759C` 8,
  `6DEAA0` 7, `6FE8A8` 6, `680F50` 8 (one-kanji stone-pool labels) and nine 1-4-row streams.
- `72xxxx` leftovers: **91 / 2** - `7246A8` 46, `7234D4` 45 (the Hikaru-room / pro-exam talk).
- story leftovers `74xxxx`/`75xxxx`: **81 / 2** - `74775C` 43, `75CD30` 38.
- problem-course leftovers: **24 / 1** - `7616CC` (briefings `1-15` and their result lines).
- `687404`: 35 rows are **kept JP by ruling** (digits, kanji counters, 洪秀英) and need no
  translation.

### Scratch

`work/batch3f/`: `mk_draft3f.py` (stream enumerator + exact-JP reuse lookup + the
lesson/story/title/briefing self-checks and the token audit), `left_jp.txt` (every open row
of the 30 streams), `en_<stream>.tsv` (the drafts), `draft_<stream>.tsv` (the output),
`textins.log`, `scratch.gba`.
