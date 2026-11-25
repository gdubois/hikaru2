## Pass 13 - english batch 2b the tutorial / analysis block (2026-11-25)

### Scope
**557 English lines** appended to `text/EN/slots.tsv` (the overlay now holds 1322
lines), covering the 56 tables pass 10 and pass 12 left open:

- the campaign parlour choice lists `75C600` (18 rows), `75C618` (9 - destinations),
  `75C640` (12 - lobby activities); `0x75C604` was already batch 1's `No`;
- the 46 問題コース (problem-course) result and analysis tables `75D120`-`77FDE0`
  (**354 rows**);
- the life-and-death status words `7BEC10` (4) and the life-and-death tutorial
  commentary stream `7BECC4` (140 rows);
- the BG effect-line asset names `6F74C4` (5);
- the leftovers pass 12 named: `6DF4C0` (12 problem-course answer choices),
  `6DFFC0` (the last `はい`), `6B1D9C` (Hikaru's `フー、`), `6F7320` (1 row - the
  control-hint row `0x6F761C`, see the remainder).

Drafted in `work/2b_{a,b,c,d}.tsv` (whole-file writes, per pass 12's gotcha) and merged
with one append; `git diff --numstat` for `slots.tsv` is **570 insertions / 0 deletions**,
so the 818 pre-existing lines are byte-identical.

### Structure learned
- The `75D120`-`77FDE0` tables are one row per problem-course problem: a verdict
  (`正解です。` / `惜しい` / `失敗です。` + `よく考えてみよう`) followed by the analysis
  sentence, written in the game's move notation - `1W`, `2B`, point labels `Ａ`-`Ｄ`,
  `Ｗの手`, margins in moku (`７目`. `持碁` for a draw). Row families repeat across the
  difficulty tiers, and two slots can hold the same string (`0x7C14CC`/`0x7C151C`).
- `7BECC4` is the 死活 (life-and-death) lesson commentary - the nakade / fake-eye
  drill (`３目中手`, `欠け眼`, `打ち欠き`) - and `7BEC10` holds the four status words
  its boxes show (`生きています` / `生きていない` / `眼`-forms).
- `6F7320` is the internal FX/BG picker: `No.NN` + a compound series/action name in a
  2-8 column field (`炎系ツギ`), the same data `0x76C0D0`-family screens pick from.
  `6F74C4` is the five guardian effect-line names.
- No sprintf (`%`) token appears anywhere in this block's JP (checked: 0 rows), so no
  format-string handling was needed in the analysis lines.

### Column budgets (gate)
`python3 -X utf8 tools/enwidth.py <range>` (the range is the positional argument) -
every block this batch touched:

```
75C600-77FDE0   0 over-budget slot(s)
7BEC10-7BEC34   0 over-budget slot(s)
7BECC4-7BFD18   0 over-budget slot(s)
6F74C4-6F75D4   0 over-budget slot(s)
6DF4C0-6DF4F0   0 over-budget slot(s)
6F761C-6F761C   0 over-budget slot(s)
```

New pytest gate `tests/test_enwidth.py::test_tutorial_block_within_budget`: 0
over-budget lines among the 53 named block tables **and** every one of their slots
carries an overlay line. One budget-forced wording, logged like pass 12's `0x6C1CD4`:
`0x7C09D0` `小さな石を取っても、本体を生かしたら失敗です。` (JP 46 cols) ->
`Take a few, but the main group must stay dead.` (46 exactly; the full "…if the main
group lives, you fail" needs 49).

### Wording
- Game-1 reuse: `正解です。` -> `Correct.` verbatim (`0x774D28`, `0x775998`), the
  `はい`/`いいえ` pairs -> `Yes`/`No`. `tools/g1align.py`: 12 shared JP strings,
  **wording differs: 2** - the sanctioned full-name rows only.
- Game 1's tutorial vocabulary carries the analysis: `kou`, `moku`, `atari`, `yose`,
  `sente`/`gote`, `dame`. `黒`/`白` render as **B / W** inside the analysis boxes (the
  fields are 2-6 cols wide); game 1 spells Black/White only in its wider tutorial
  boxes - deviation logged, glossary row added. Move labels `B1`/`W2`, point labels
  `A`-`D`.
- New terms (glossary rows): `中手` = nakade (`3-moku nakade`), `欠け眼` = fake eye
  (game-1 v0.3 wording), `打ち欠き` = uchi-oki, `サバキ` = sabaki, `味` = aji.
- Parlour rooms (`75C618`/`75C640`): the Tengen room, the press room, the great hall,
  the lobby, the Go class, the Go lectures - the 12-14 column fields clip the verb to
  `Go to …`.
- `6F74C4`: `Seiryu FX` / `Byakko FX` / `Suzaku FX` / `Genbu FX` / `Kirin FX` -
  romanised because `Blue Dragon` (11 cols) does not fit the 10-column field.

### Remainder (exact)
149 rows still untranslated, all named, nothing else open:

| table | rows | why |
|---|---|---|
| `6F7320` | 105 | the FX-pick asset names (`No.01 炎系ツギ` …). The name fields are 2-8 columns wide; the pick screen has never been rendered, so the widths are unmeasured and half-blind naming would be wasted work. The row worth having now - the 【操作説明】 control hints `0x6F761C` - is translated (`Controls / ＋:Move / Ａ:OK / L,R:Set FX / B+L,R:Set BG / A+L,R:Board / START:End`). Proposed scheme once the screen is on camera: uniform series+action compounds, `FireLink FireBest FireTake FireAny WaterLink … BoltLink … FlowerTake … SpaceBest`; JP line 1 keeps `No.NN`. |
| `6D7774` | 40 | `[01]`-`[28]` control-byte stubs - engine args, not text (pass 12 ruling). |
| `6D7B28` | 1 | `0x6D7B50` `スヨンとの約束が↓あります` - stays Japanese with the 洪秀英 ruling. |
| `6D0498` | 3 | `I nigiri.` / `You'll take black.` / `I'll take black.` - **the JP ROM already ships these in ASCII English**; nothing to translate (format surprise). |

### Verification
- `pytest tests/test_enwidth.py` 5 passed (new block test included); `tools/g1align.py`
  12 shared / 2 sanctioned diffs.
- `tools/textins.py "rom/Hikaru no Go 2 (Japan).gba" --en text/EN --out
  work/g2recon/batch2b/scratch.gba` - rc 0, all 1322 slots mapped, cp932-clean, no
  warnings (`work/g2recon/batch2b/textins.log`).
- `tools/textex.py reassemble` - 114/114 streams byte-identical, 0 write problems.
- No on-screen proof yet: the tutorial routes are in build with the mode-internals
  work, so this batch's gate is the programmatic one above.

### Gotchas
- A slot key must be the table row's **slot** column, never the string offset: the
  `6F7320` hint row is `0x6F761C`; writing the offset made `textins` refuse it
  (`slot 0x7761C holds 28004008, not a 0x08xxxxxx pointer`).
- `enwidth.py`'s range is the positional argument (`enwidth.py 75C600-77FDE0`), not a
  `block` sub-command.
