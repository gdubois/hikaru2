## Pass 20 - english batch 3b: the 7808E0 problem-course stream speaks English (2026-11-25)

### Scope

**754 `inline` rows appended to `text/EN/slots.tsv` (the overlay now holds 2968
lines): the whole of stream `7808E0`** - the last 754 of its 784 slots, so the
largest single inline stream is now closed. The file was rebuilt as
`git show HEAD:text/EN/slots.tsv` + one append: **754 insertions / 0
deletions**, all earlier lines byte-untouched.

Pass 18's half-done arcs were already closed before this batch opened:
`702B48` and `704C7C` enumerate 0 left (someone landed them between pass 18's
map and this batch), so batch 3b went straight to the map's biggest stream.

### What 7808E0 is (content read, no new route)

Not the survival-ladder saga pass 18 guessed from its size: the JP reads as a
**problem-course / tutorial quiz narration** - black-to-play problems with A-C
choices (atari, ladder, oiotoshi, snapback, capture-race, life-and-death,
territory frames, endgame dame/dead-stone counting) plus a beginner quiz
("Which tool is used to play Go?", dice / cards / tire as decoy options).
No shot proof is possible yet - no route reaches these screens; the gates are
enwidth-inline, g1-grep and the cp932 textins build.

### Wording (game-1-aligned, new strings)

- g1 grep: **0 of 754 JP rows appear verbatim in `../hikaru/text/script.tsv`**
  (0 reuse - lower than batch 3a's 3.4%; the quiz narration is game-2-only).
  The **vocabulary** was still taken from g1: シチョウ -> ladder, オイオトシ ->
  oiotoshi, ウッテガエシ -> snapback, 両アタリ -> double atari, 着手禁止点 ->
  illegal point/play, 二眼 -> 2 eyes, ダメ -> dame, アゲハマ -> prisoners,
  目 -> moku, 持碁 -> draw, B/W stone notation (batch 2b's convention).
- New terms this batch used (glossary-compatible): 打ちカキ -> **uchi-oki**
  (the glossary 打ち欠き throw-in that makes the fake eye; this stream spells
  it in kana), ハネツギ -> **hane-connect**, ノビ -> extend, ヒラキ ->
  extension, シマリ -> **shimari**, 一間トビ -> one-space jump, 大場 ->
  biggest point, キズ -> weakness, セキ -> seki (pass 13's `1-6. Kou / Seki`),
  空きスミ -> open corner. The instruction register is neutral second-person
  ("B's turn.", "If W2 plays, ..."), matching the batch-2b analysis boxes -
  these lines have no speaker, so the age-tier voice rule does not apply.
- ①② tokens: none in this stream; the control chars present were △ □ × ～ and
  they round-trip as-is (A~C became ASCII "A-C").

### Surface truth

No new box: all slots sit in the pass-18 story-bubble range (26 cells a line,
height follows the string). Worth recording: **JP lines in this stream run up
to 64 display columns with no `↓` at all** - the JP itself overruns the 26-cell
box and the engine wraps it anyway. So the 26-cell budget is an English-side
law, not a JP-side one; every EN line here carries its own `↓` at a space and
is <= 26 cells (max four rows per string used).

### Gates run

- `tools/enwidth.py 700000-7DFFFF --inline` on the new overlay: **0
  over-budget slots**; pre-existing `0-6DFFFF` flags measured 121 before and
  after the append (batch 2b's choice labels and the low-ROM pools; untouched,
  unchanged).
- `tools/g1align.py`: 12 shared JP strings, 2 differing - the two sanctioned
  name rows only; no new divergence from these 754.
- `python3 -X utf8 tools/check.py`: green (93 passed, 12 skipped).
- cp932 sanity: `tools/textins.py` over the new overlay -> `work/batch3b/
  scratch.gba`, rc 0, no warnings; the batch's strings land at
  `0xFB4488`-`0xFCAFCx` in the tail.
- Draft pipeline (kept under `work/batch3b/`): `remainder.py` enumerates the
  per-stream inline remainder, `e0_left.txt` the 370 unique JP rows,
  `tr_e0.py` the ordinal -> EN table (slot-keyed generation per the pass-18
  gotcha: no numbered `edit` PUTs), `mk_draft.py` emits the draft and asserts
  full unique coverage + a 26-cell self-check before the gate runs.

### Remainder for batch 3c (inline slots left: 4,458 of 5,944)

By stream file (left / total): `72EA24` 532/532, `748CB8` 411/432, `73C808`
329/329, `754EC4` 322/322, `71C678` 237/237, `729BA0` 191/191, `7258A0` 171/171,
`7C6284` 133/133, `7D46B4` 113/113, `687404` 108/114, `7B24C4` 94/94, `7CDE94`
94/94, `7D0FB4` 90/90, `7AAD40` 89/89, `7AD3C4` 85/85, `7C3384` 79/79, `746290`
76/76, `712190` 73/73, `7447C8` 69/69, `7CA994` 68/68, `7B03A4` 66/66, `7B81A4`
64/64, `7B5A44` 63/63, `717A7C`/`7193E8`/`71AC60` 60 each, `714128` 59,
`715E10`/`7BC694` 57 each, `7246A8` 46, `7234D4` 45, `7BA184` 44, `74775C` 43,
`75CD30` 38 - then the small files (`011D1C` 28, `019B00` 28, `02DC8C` 27,
`0357E0` 26, `7616CC` 24, `016EF4` 23, ... per `work/batch3b/remainder.py`).

Deliberately NOT opened by this batch: `687404` - it is the label/name pool
(digit rows ０-９, kanji counters 一-六, honorific fragments くん/さん, staff
credits that stay JP per decisions 11, 洪秀英 that stays JP until the
controller rules). Several of its rows want EN == JP or a ruling, not a
translation; it needs a controller decision before it is "done".
