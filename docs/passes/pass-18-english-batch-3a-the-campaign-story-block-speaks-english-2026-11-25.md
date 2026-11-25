## Pass 18 - english batch 3a: the campaign story block speaks English (2026-11-25)

### Scope

Translation of the `inline` corpus pass 16 extracted: **711 story/tutorial rows**
appended to `text/EN/slots.tsv` (the overlay now holds 2214 lines), drafted
campaign-first - the screens `tools/routes/campaign_tutorial.txt` renders - then
the deepest reach into the same stream families at the same quality. Also the
first **shot-proven English on the campaign screens** (blue story bubble, purple
and yellow lesson bubbles, the lesson label box).

Row map of what landed (slots, not bytes; the `text/` file is the stream):

| stream | rows | what it is |
|---|---|---|
| `702B48` 53, `704C7C` 73 | 126 | the 葉瀬中 理科室 story and the Hikaru-room / Sai dialogue |
| `706490` 68 | 68 | the parlour / insei-league talk (rank groups, 院生試験) |
| `707E20`-`70E480` (`707D70` 35, `709974` 50, `70A5F4` 59) | 144 | insei practice, league promotion, the qualifier |
| `70CCE0` 69, `70FF2C` 83, `710F50` 39 | 191 | the pro-exam arc: Waya's advice, the exam hall, first opponents |
| `7A5844` 30, `7A6AB4` 59, `7A8AA4` 55 | 144 | the tutorial lessons 1-1 / 1-2 / 1-3 (Sai's and Hikaru's bubbles) |
| `6DF5CC` 38 | 38 | the 問題コース briefing bubble ("Correct." / "Next: the ko shape.") |

`text/EN/slots.tsv` diff: **711 insertions / 0 deletions** - the 1503 lines that
were there are untouched (the file was rebuilt as `git show HEAD:` + one append,
so the audit is exact).

### Surface truth, measured on the scratch (this is what the budget work proved)

- **Story bubbles: 26 half-width cells a line, and the box height follows the
  loaded string.** JP f4835 and EN f4835 draw the *same* bubble width, and EN
  f4950 renders **three** rows where the JP string needed two. So the box is not
  sized from the JP text; pass 16's 178 px / 26-cell figure holds here.
- **Lesson-screen bubbles take 22 cells, not 26, and the engine breaks an
  over-long line MID-WORD.** Proof: `Many black stones go down` broke as
  `go d|own`. English there must carry its own `↓` at a space; every
  `6DF5CC`/`7A5844`-`7A9FFF` line is now ≤ 22 cells (112 rows re-wrapped, then
  the ragged 5-row ones rewritten shorter).
- **The lesson label box is 10 cells a line and renders English**: `1-1 / What is
  Go`, `1-2 / Surround`, plus the `◎Play` key line (label table `0x750B50+` and
  the in-stream title rows).
- **The text types out glyph by glyph**, so a shot taken early shows a truncated
  line: `there's nobod` at f4835 became `there's nobody left to / play ①②.` at
  f4950. Mid-typing is not overflow - read the later frame.
- **①② (`0x8740`/`0x8741`) are name tokens, not punctuation**: on screen they
  draw the player's name (`コナミ` at the default). Keep them byte-identical;
  rows left as `①`/`②` only render as the token glyph (that is the lone `§`
  bubble at f25200 - an untranslated name-token line, in the remainder).

### Game-1 reuse (measured, `work/batch3a/g1overlap.py`)

- **24 of 711 rows (3.4%)** have JP that appears verbatim in
  `../hikaru/text/script.tsv` - the campaign story is game-2-specific, only set
  phrases carry over. That is the honest number; the expectation of "heavy
  overlap" is false for this corpus.
- **12 rows use g1's wording** (11 adopted + 1 already matching): `Let's begin.`
  (お願いします x6, matching batch 1's single existing row), `Heh heh, that's
  right.`, `Alright.`, `Correct.`
- **One logged deviation**: ありがとうございます stays **"Thank you for the
  game."** - 16 existing batch-1/2a `ptr` rows in the match-dialogue tables
  already say that; g1 says "Thank you very much." Consistency inside game 2
  won over the g1 form (the 11 new rows match the 16 shipped ones).

### Tool: `tools/enwidth.py --inline`

`surface(slot)` now returns the per-surface box for the inline streams, and
`audit(..., inline=True)` checks it instead of the JP-line proxy: 26 cells for
the stream-slot range `0x700000`-`0x7DFFFF`, 22 for the lesson/briefing ranges
(`0x6DF5CC`-`0x6DFEE8`, `0x7A5844`-`0x7A9FFF`), 10 cells / ≤3 lines for the label
table and in-stream titles, and `(None, None)` outside - so a low-ROM code
literal (`0x1BAD0`'s status format string) keeps the JP proxy instead of being
guessed into a bubble. `tests/test_enwidth.py::test_inline_stream_surfaces_fit_their_boxes`
gates the whole `700000-7DFFFF` block inline (0 flags) plus the four surface
lookups.

### Shot proof (read, not just taken)

`work/batch3a/scratch.gba` = `textins` over `text/EN` (2214 slots, no warnings);
shots in `work/batch3a/`, sheets `sheet1`-`sheet5`, `storystrip`, `typewriter`,
`cmp4835`. English read on screen: f4835/f4950/f5300/f5700/f6900/f7300 (理科室
blue bubble, 3-row growth), f8500 (name token), f12040/f14900/f15200 (Hikaru's
room, Sai), f17760/f18100/f18500 (label `1-1 What is Go` + briefing bubble),
f22300-f24000 (yellow Hikaru bubble, 3 rows), f30000-f33600 (label `1-2
Surround` + `◎Play`, purple `You can't play there.`). No mojibake, no clipped
line, no glitched tile.

### Gotchas

- Pass 16's "26 cells" was measured on the *story* bubble and does not hold for
  the lesson bubbles (22, mid-word break). Both figures are now in
  `enwidth.py`'s table with the frames that proved them.
- The shared route's frame budget (25,574) is JP-timed: with English typing,
  lesson 1-1 is still running when the presses stop, so the label box for 1-2
  never shows. Fix without touching the shared route: copy it and append press
  cycles (`work/batch3a/tut_long.txt`, 110 extra `2 a / 148 -` pairs).
- Drafting data files with numbered `edit` PUTs is error-prone: one off-by-one
  PUT replaced a whole `slot<TAB>` prefix and silently duplicated a slot
  (`0x7A75B0`) while dropping its neighbour (`0x7A7718`). The audit's
  missing/extra + duplicate check caught it; scratch TSVs are now rewritten by
  small slot-keyed scripts (`fix.py`/`fix2`-`fix5`) instead.
- 5 pre-existing `ptr` flags remain in `6DF4C0`-`6DFFC0` (batch 2b's uppercase
  choice labels over their JP budget) - untouched, outside this batch.

### Remainder for batch 3b (inline slots left: 5,212 of 5,944)

By stream file (left / total): `7808E0` 754/784, `72EA24` 532/532, `748CB8`
411/432, `73C808` 329/329, `754EC4` 322/322, `71C678` 237/237, `729BA0` 191/191,
`7258A0` 171/171, `7C6284` 133/133, `7D46B4` 113/113, `687404` 108/114,
`7B24C4` 94/94, `7CDE94` 94/94, `7D0FB4` 90/90, `7AAD40` 89/89, `7AD3C4` 85/85,
`7C3384` 79/79, `746290` 76/76 - then ~81 smaller files (≤ 70 rows each). The
partially-done files are the campaign arcs (`702B48` 20 left, `704C7C` 20,
`746290`-style lesson extras): finish those arcs before opening new ones.
No route proves the screens behind `72EA24`/`748CB8`/`73C808`/`754EC4` yet -
they need their own cold route (probably the surviving-server and survival modes).
