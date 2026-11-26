## Pass 22 - english batch 3d: the Go Festival, the outings and the pro-exam finals speak English (2026-11-25)

### Scope

**888 `inline` rows appended to `text/EN/slots.tsv` - three streams closed whole**:
`73C808` (329/329), `754EC4` (322/322), `71C678` (237/237). The overlay now holds
**4,797 rows / 4,875 lines**. The file was rebuilt as `git show HEAD:text/EN/slots.tsv`
plus one append: **888 insertions / 0 deletions** (`git diff --numstat`), every earlier
row byte-identical, 0 duplicate slots.

Inline rows speak English now: **3,391 of 5,944** (2,553 left).

### What the three streams are (content read; no new route, no shot proof)

Still no route reaches these screens; the gates are enwidth-inline, the g1 grep and the
cp932 `textins` build.

- **`71C678`** (`0x71C678`-`0x722BB0`, 237 rows): the **pro-exam finals calendar**. Day-1
  nerves in the exam hall, the examiner's rules read out (総当りのリーグ戦 round-robin
  league, 全１３局, all on a 13x13 board, colour set with the pairings, top three pass),
  the branch where ① misses the first day, the big-laughing rival who "couldn't sleep
  last night", Fuku (フク) already three losses down, 伊角's blunder game seen through
  伊角/進藤 both, 越智's 全勝 talk, and the age-limit candidate who lets go of the cliff.
  Speakers named in the JP: 進藤, 和谷, 伊角, 福井/フク, 奈瀬, 越智, 佐為.
- **`73C808`** (`0x73C808`-`0x743BA4`, 329 rows): the **Nase Asami arc and the Ochi arc**.
  The 囲碁フェスティバル (three days, day one the 23rd) with the 指導碁 stall and the
  argument that makes 真柴充初段 play ① (and lose), Nase's 16th birthday (May 10) spent
  at the Ki-in, the finals pairing with ① ("my first and last game of the pro exam"),
  Ochi's home lessons after his own, and Ochi's pass celebration with his grandfather.
- **`754EC4`** (`0x754EC4`-`0x75C16C`, 322 rows): the **outing / encounter block** - the
  same Go-parlor invitation shapes as 72EA24 (pass 21) in the town and at the Ki-in, the
  problem-course tutor with his 合格点 (pass mark), the hamburger/sushi/ramai food pick,
  and the shopping scenes: Hikaru's 「５」 clothes and Sai's 「碁」 pun, Nase's two-dress
  dilemma, Sumikoro's dyed hair, Heihachi's clothes promise, Iijima dragged to the
  festival by Nase, and Makishiba's empty teaching stall.

### Wording (game-1-aligned, cross-batch reuse measured)

- **Cross-stream reuse measured first**: 48 of the 777 unique JP strings of this batch
  already had English rows shipped in earlier streams (the Go-parlor invitations and
  partings in `72EA24`/`748CB8`, greetings, thanks lines, the ・ dot runs). Those keep
  the shipped wording **verbatim** - `mk_draft.py` maps by exact JP, so a string also
  appearing inside this batch speaks the same English in all three streams.
- **g1 grep: exactly 2 rows** have JP that appears verbatim in `../hikaru/text/script.tsv`
  (`負けちゃった。` at `0x73E198` and `0x7202B8` -> g1's "I lost."). Lower than 3c's 1 -
  these arcs are game-2's own. The vocabulary still comes from g1/the glossary: ladder,
  oiotoshi, snapback, dame, moku, prisoners, insei, qualifier/finals (pass 18),
  院生研修 insei practice, 指導碁コーナー the Go class.
- New wording, logged in `glossary.md` (additive): 葉瀬中 = **Haze junior high** (game 1
  spells it "Haze"), 本田さん = **Honda-san** (a finals candidate; reading unverified, no
  furigana anywhere in the ROM), 囲碁フェスティバル = **the Go Festival**, 指導碁 =
  **teaching game** (the story word; "the Go class" stays the place label), 調整手合い =
  **tune-up game**, 総当りのリーグ戦 = **round-robin league**, 手番 = **colour**,
  合格点 = **pass mark**, 半目 = **half a moku**.
- The batch's only wordplay: 「碁」と「５」 (0x758BC4) - kept as a gloss, "Aren't you
  punning on 'Go' and 'five'?", after Hikaru's "I've always loved the number '5'!".
- ①② name tokens, `～`, △ and the ・ runs round-trip; a token-count audit over all 888
  rows finds **0 mismatches** against the JP. The JP's own leading full-width-space rows
  (the thought bubbles 0x741A78/0x7428D4, the SFX row 0x757D80, the stall sign row
  0x75ADB0) keep their indent byte-for-byte; `（ ）` thoughts stay `( ... )` with the
  continuation space, per batch 3a/3c.

### Surface truth

All 888 slots sit in the 26-cell story bubble (enwidth's inline table). The JP side
confirms pass 20 again: **387 of the JP lines here exceed 26 cells (longest 40)** - the
box wraps the JP anyway, so 26 cells is an English-side law. Every English line carries
its own `↓` at a word boundary, is **<= 26 cells** and uses at most four rows.

### Gates

- `tools/enwidth.py 700000-7DFFFF --inline`: **0 over-budget**. `0-6DFFFF`: **121 before,
  121 after** (untouched). `687404-688084 --inline`: **3**, the same pre-existing batch-1
  mode labels as in pass 21.
- Stricter self-check (EN line vs the JP line at the same position): 548 of 888 rows have
  an EN line wider than the JP's - **not** the flag class here, because the JP itself
  overruns the 26-cell box (see above) and no EN line exceeds 26 cells. `mk_draft.py`
  prints it as advisory only.
- `tools/g1align.py`: 12 shared JP strings, 2 differing = the two sanctioned full-name
  rows - unchanged from pass 21.

- `tools/textins.py` over the whole overlay -> `work/batch3d/scratch.gba`: **rc 0, no
  warnings**; this batch's strings land at `0xFD2A75`-`0xFDA619` in the tail. Overlay
  audit: 4,797 rows, **0 duplicate slots**, every line cp932-encodable, no JP left in any
  English line of the batch.
- `python3 -X utf8 tools/check.py`: **93 passed, 12 skipped** (includes
  `tests/test_enwidth.py`, which gates the whole `700000-7DFFFF` block inline at 0 flags).

### Voice notes (read from the shipped rows of the same characters)

- 奈瀬 (Nase): warm, teasing, self-motivational; contracted "I'll", never saccharine.
  Her "I'm kidding" rows stay flat ("I'm joking. Just kiddin.").
- 越智 (Ochi): precise, formal, rival-language ("My goal is to win them all", "you aren't
  even worth thinking about"); his soft side only in the 康介 scenes.
- 真柴 (Makishiba): bluster first, self-pity right after ("Welcome, welcome!" -> "Why am I
  so unpopular...?"); the only pro who calls himself by full name + rank.
- 和谷 (Waya): casual "y'know / let's", teases ① and 奈瀬 alike; 伊角さん for Sumikoro.
- フク (Fuku): childlike short lines, "Hee hee"; ①② rows keep the tokens bare.
- The loud rival (0x71DF1C+, 0x75608C+): "Gwahahaha!" for がははは, bluster without malice.
- The age-limit candidate (0x721D7C+): tired, self-deprecating; the cliff metaphor kept
  literally ("at last my hand slipped off the cliff").

### Draft pipeline (kept, reusable)

`work/batch3d/`: `en_{71a,71b,73a,73b,73c,75a,75b}.tsv` (slot-keyed EN for the NEW JP of
the batch), `mk_draft.py` (exact-JP expansion inside and across the three streams, the
shipped-wording reuse map, a generator for the ・ dot runs, and the 26-cell / four-row /
token self-checks) -> `draft_{71C678,73C808,754EC4}.tsv`, 888 rows. Same shape as
`work/batch3b/` and `work/batch3c/`.

### Remainder for batch 3e (inline left: 2,553 of 5,944, 81 stream files)

`729BA0` 191, `7258A0` 171, `7C6284` 133, `7D46B4` 113, `7B24C4` 94, `7CDE94` 94,
`7D0FB4` 90, `7AAD40` 89, `7AD3C4` 85, `7C3384` 79, `746290` 76, `712190` 73,
`7447C8` 69, `7CA994` 68, `7B03A4` 66, `7B81A4` 64, `7B5A44` 63, `717A7C`/`7193E8`/
`71AC60` 60 each, `714128` 59, `715E10`/`7BC694` 57 each - then 59 smaller files
(<= 57 rows each), per `work/batch3b/remainder.py`. `687404` still shows 35 rows: those
are the digit/counter rows and 洪秀英 kept Japanese by the pass-21 ruling, not a debt.

Streams fully closed so far: `7808E0` (pass 20), `702B48`, `704C7C`, `72EA24`, `748CB8`,
`687404` (translated-or-kept-JP, pass 21), `71C678`, `73C808`, `754EC4` (this batch).

### Things the controller should look at

- **本田さん** (0x757CA4/0x757CBC) is a story character, not the staff credit
  本田敏則; the glossary row flags it and the reading is unverified.
- **葉瀬中 = Haze** comes from game 1's v0.3 ("Haze go club"); this is its only mention
  in game 2, so the two patches now agree on the school's name.
- 0x75ADB0/0x75B6D4 are **sign-like rows inside a story stream** (「指導碁コーナー」
  with the JP's own wide indent) - translated as the label "the Go class", not as prose.
- The 5 '5'-clothes rows (0x758A34-0x758BC4) carry the only JP-side pun; if the controller
  wants the pun to land in English, it is a copy call, not a width call.
