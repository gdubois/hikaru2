## Pass 24 - english batch 3e: the study-group audition and the lesson screens speak English (2026-11-25)

### Scope

**796 `inline` rows appended to `text/EN/slots.tsv` - six streams closed whole**:
`729BA0` (191/191), `7258A0` (171/171), `7C6284` (133/133), `7D46B4` (113/113),
`7B24C4` (94/94), `7CDE94` (94/94). The overlay now holds **5,593 rows / 5,671 lines**.
The file was rebuilt as `git show HEAD:text/EN/slots.tsv` plus one append:
**796 insertions / 0 deletions** (`git diff --numstat`), every earlier row
byte-identical, 0 duplicate slots.

Inline rows speak English now: **4,172 of 5,944** (1,772 left), counting `inline` rows in
`text/*.tsv` whose slot is overlaid - by that same count the batch started from 3,376, so
pass 22's 3,391 sits 15 rows higher on a looser tally.

### What the six streams are (content read; no new route, no shot proof)

Still no route reaches these screens; the gates are enwidth-inline, the g1 grep and the
cp932 `textins` build.

- **`7258A0`** (`0x7258A0`-`0x7292A4`, 171 rows): the **study-group audition**. Waya brings ①
  to the Ki-in, the `sai` gossip from the server arc comes back, then Morishita's test game:
  Waya plays ① while Morishita judges ("From that game I will judge his strength",
  "Whether he joins the study group depends on that result"), ① answers the yes/no prompts,
  and the stream ends with the invitation to Morishita's house next week.
- **`729BA0`** (`0x729BA0`-`0x72E0E8`, 191 rows): the **Morishita-house block** and its
  aftermath. The new names of the batch: 冴木 Saeki, the 4-dan at the Ki-in who takes ① to
  the drill ("①, this is Saeki,↓4-dan"), and しげ子 Shigeko, Morishita's eldest daughter
  (0x72BA50), who coaches ①② about the pro exam. Waya's pro-exam talk, the "study group"
  rounds with 森下九段, then the pass results and the report visit back to the house.
- **`7B24C4`** (`0x7B24C4`-`0x7B4054`, 94 rows): **lesson 2-1 Atari** - the exercise
  instructions and the capture drills ("Find a stone you can↓take, put it in atari↓and
  capture it"), 20 title rows (2 rows and 6 rows with the Д石を打つ hint).
- **`7C6284`** (`0x7C6284`-`0x7C881C`, 133 rows): **lesson 3-2 石の動きの基本** - stone
  movement, escape and the 3-4 ladder-like runs on the practice goban.
- **`7CDE94`** (`0x7CDE94`-`0x7CF6FC`, 94 rows): **lesson 3-4 地の作り方、破り方** - making
  and destroying territory, the two-space extension, the low-side shape judgement.
- **`7D46B4`** (`0x7D46B4`-`0x7D6138`, 113 rows): **lesson 3-6 終局について** - dame, dead
  stones, seki and counting the territory, ending on "For the end of the↓game, just grow
  used↓to it."

### Budgets and the width gate

- Story streams: 26 cells a line (the 26-cell bubble, pass 18). Lesson screens
  (`7B24C4`/`7C6284`/`7CDE94`/`7D46B4`): **22 cells a line** - these are the same screen as
  the `0x7A6AB4`/`0x7A8AA4` lessons, whose 22-cell budget `tools/enwidth.py` already knows;
  enwidth only lists the `0x7A5844`-`0x7A9FFF` range, so the batch self-checks the four new
  lesson streams at 22 in `work/batch3e/mk_draft3e.py` rather than trusting the 26-cell
  story figure.
- Title rows (`２－１`, `３－２`, `３－４`, `３－６`): **10 cells a line and the JP's own row
  count** - the engine paints the title strip at a fixed height, so a title may not grow.
  Every title row of this batch matches its JP row count exactly (2-row titles and the
  6-row `…↓ ↓ ↓ ↓Д石を打つ` variants, including the two `Д選択` -> `ДSelect` rows).
- Body rows at most 4 lines; the greedy word-wrap (`reflow`) breaks over-budget lines at a
  space, and rows whose JP starts with the JP's U+3000 indent keep that indent at the head of
  the first line.
- `tools/enwidth.py … --inline` is **0 over-budget** on all six ranges and over the whole
  `700000`-`7DFFFF`; `0-6DFFFF` stays at its 121 pre-existing flags, `687404` at 3.
- Control-token audit: every ①②③④⑤⑥△♪□○→◆─×＋＜＞～ДЕЁЗИВ in a row matches the JP count
  (0 flags over 796 rows); `textins` writes all 5,593 rows cp932-clean (rc 0, batch strings
  land at `0xFDA62F`-`0xFE1BFC`).

### g1 and cross-batch reuse

- **g1 overlap: 0 strings.** No JP string of these 796 rows exists in
  `../hikaru/text/script.tsv`; `tools/g1align.py` still reports 12 shared strings / 2
  sanctioned name-row differences - unchanged by this batch.
- **Cross-batch reuse: 44 rows / 17 unique JP strings** already had English somewhere in the
  patch, and all 17 keep that shipped wording verbatim. The lesson-screen stock lines are the
  bulk of it: `Correct.`-family praise (`よくできました。` -> `Well done.`), `Yes.`/`Yes!`,
  `Quite right.`/`Quite so.`, `You can't play there.`, `Would you like to try↓again?`,
  `Now let's practice.`, `Cheese . . .`, `Thank you for the game.`, the dots rows and the
  Waya bits from the 73C808/754EC4 outings (`Morning.`, `Hee hee.`, `He's off already.`,
  `See you.`, `Okay!`, `Wah!`, `Oh, 1.`/`Hey, 1.`). Where the problem course (`7808E0`) and
  the lesson screen word the same JP differently, these rows take the **lesson-screen** form,
  because that is the screen they will render on.

### 3f remainder map (recounted after this batch)

`700000`-`7DFFFF` has **1,478 inline rows left in 43 streams**; the rest of the 1,772 sits in
the low streams (including the 35 kept-JP label-pool rows ruled in pass 21).
Unstarted streams, biggest first: `7D0FB4` 90, `7AAD40` 89, `7C3384` 79, `7CA994` 68,
`7B03A4` 66, `7B81A4` 64, `7B5A44` 63, `7BC694` 57, `7BA184` 44, `746290` 76, `7447C8` 69,
`717A7C` 60, `7193E8` 60, `71AC60` 60, `712190` 73, `714128` 59, `715E10` 57, `7246A8` 46,
`7234D4` 45, `75CD30` 38, `7616CC` 24, `767980` 13, `772708` 6, then 21 streams of 1-5 rows
(`7648E4`, `765D34`, `766A34`, `769704`, `76B300`, `76BF18`, `76CEF0`, `76DA94`, `76E3F8`,
`76FD50`, `77060C`, `770F98`, `774370`, `774B78`, `776888`, `777AA8`, `7BEC80`, `7C0A10`) =
62 rows. The surviving lesson streams (2-2, 2-3, 2-4, 2-5, 3-1, 3-3, 3-5 and the rest of the
`7B5A44`-`7D0FB4` band) are the natural 3f set: the voice, budgets and title-row rules are
now all fixed here.

### Things the controller should look at

- **冴木 (Saeki)** is a story player - the 4-dan at the Ki-in, male ("彼は冴木四段",
  0x72A2C0) - and the patch now also carries the romanised staff credit 冴木光二 =
  *Saeki Koji* (0x68741C, romanised by the pass-21 pool ruling). Same surname, two unrelated
  people; the glossary row says so. If the controller wants the credit disambiguated or back
  in JP, that row is in batch 1/pool territory, not in this batch.
- **しげ子 = Shigeko** (Morishita's eldest daughter) has no furigana anywhere in the ROM; the
  reading is the ordinary one and is flagged in the glossary.
- **`ちぇーっ。` -> `Cheese . . .`** is kept verbatim from pass 21's `70CC4C` (0x70F240), but
  it reads as the food here too (`729BA0` 0x72B590 is Waya sulking). A better English
  interjection should change all three rows at once (`0x70F240`, `0x727294`, `0x72B590`), not
  one - that is a copy call for the controller, not a width call.
- **In-stream lesson titles are not the menu labels.** The 0x750B50 lesson-plan table (pass 22)
  ships `3-6.↓Ending the↓Game`, `3-4.↓Making↓Territory`, `2-6.↓Capture`; the lesson screens
  themselves say what the JP says: `3-4↓Making↓Territory` and `3-2↓Moving↓Stones` agree, but
  `3-6↓終局について` is two rows in the JP, so the title strip carries `3-6↓The End` and the
  three-word menu label would not fit.
- The `7CDE94`/`7D46B4` lesson rows are the first English on the **territory-counting**
  narration (dame, dead stones, seki). They use the pass-20 go vocabulary (`dame`, `territory`,
  `moku`); the unmeasured result-line formats the style guide leaves to a match-result batch are
  still untouched.
