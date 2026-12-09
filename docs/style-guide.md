# Style guide - English text (batch 1 onward)

Binding additions to `glossary.md`'s rulings for **engine-drawn text** placed through
`tools/textins.py`. Only what the glossary does not already say lives here.

## Game-1 wording is the authority

The two games share characters and set phrases. Before writing new English, grep the exact JP
string in `../hikaru/text/script.tsv` (cols: slot, len, jp, en, refs) and reuse game-1's wording
verbatim; deviate only when the column budget forbids, logging the exception in the pass log.
Audit: `python3 -X utf8 tools/g1align.py` lists every shared JP string whose game-2 wording
differs (the two name rows are sanctioned full-name rulings).

## Box budgets (measured on screen, pass 11 + dialogue shots)

The engine hard-wraps at a FIXED cell count per line and cuts MID-WORD - never trust it to
wrap nicely. Measured per-line English-cell budgets: speech bubble **16**, bottom dialogue
box **25**, purple commentary/analysis box **27**, menu-description box **10**, score panel
**10**. Insert the `↓` break yourself at a word boundary when a line exceeds the box's
budget. `enwidth.py`'s JP-derived budget overestimates bubble capacity (~2x) - on-screen
audit of bubble-block lines longer than 16 cells without a `↓` is still pending.
Rank-record name fields are engine-widened to **14 chars** (pass 17); names longer than that use
the game-1 record-screen display form (`family name + initial`, e.g. `Sumikoro S.`) - the only
sanctioned abbreviation class.

## Control tokens

`textins.py` re-encodes each line as cp932, so a control byte is written as **the glyph that
cp932 maps to it**, never as an escape or a made-up token:

| token | bytes | meaning in the output |
|---|---|---|
| `↓` | `81AB` | the engine's line break - keep it where the JP line ends |
| `①` `②` | `8740` `8741` | engine marker glyphs (player tag in the nigiri lines) - copy verbatim |
| `～` `△` `♪` | `8160` `81A2` `81F4` | prosody/decoration - keep |
| `Д` `Е` `Ё` `З` `И` | `84xx` | key-icon pictographs; keep each in front of the word it labels |

Round-trip check: every one of those characters `str.encode("cp932")` back to the byte in
`text/CONTROL.md`, so the patch never invents or drops a control code.

## sprintf and numbers

Never touch a format token (`%s`, `%2d`, `%3d`, `%-8s`, `%14s`...). Keep the argument order
(translate around the tokens, do not reorder them unless the string has exactly one token).

## Field width: match the JP string's columns

The engine drops an over-long string completely - it does not wrap or scroll. Measured on the
rank-records screen: the JP row `%3d勝 %3d敗 %3d分` (14 display columns, kanji = 2) rendered as
nothing at all when replaced with `%3d WINS %3d LOSSES %3d DRAWS` (29), and rendered fine as
`W%2d L%2d D%2d` (8). So the budget for engine text is **the JP string's own column count**, not
the pixel width of the box. Where full words cannot fit, use the short form and say so here.

- `0x2DC8C` family: **`W%2d L%2d D%2d` / `W%2d L%2d` / `D%2d`** - the no-abbreviation ruling
  cannot be met in a 14-column engine field. A wider field is a layout pass, not a copy fix;
  logged as an open item.
- Problem-course (tsumego) analysis lines, slots `0x778934`-`0x77FE20` (50, pass 108): **short
  `B`/`W` with move notation (`W2`, `B1`, `W 4`)** - the surface is written in short move
  notation and the narrow analysis lines cannot hold `Black`/`White` without overflowing, so
  the rule-22 expansion is reverted here to match the notation. A wider analysis box is a
  layout pass, not a copy fix.
- Rule 22's other sanctioned short forms (so a wider box can undo them): move notation (`B1`,
  `W2`), board point labels (`A, B or C`), and tight result/counter fields carrying a sprintf
  token (`B %s`, `W%4d`, `B:%4d m`). Bare `B`/`W` that are not colours - the score family
  above, blood type (`B type`), quiz answer pills (JP source is full-width `Ｂ`) - also stay
  short. None can hold `Black`/`White`.

## Terms this batch added (proposals for `glossary.md`; the controller owns that file)

| JP | EN | notes |
|---|---|---|
| 院生 | INSEI | the Go-institute apprentice rank (stage names, campaign) |
| プロ試験 | PRO EXAM | 本選 FINAL / 予選 QUALIFIER |
| 研修手合い | PRACTICE GAME | mode name, no v0.3 wording exists |
| フリー対局 | FREE GAME | follows the glossary 対局 = GAME |
| 通信対局 / 通信エラー | LINK GAME / a link error occurred | follows 通信設定 = LINK SETUP |
| 神の一手 | the Move of the Gods | v0.3 prose term for 神の一手 |
| 持碁 | draw (a draw) | result word, matches the result strings |
| 先番 | the first move / Black | nigiri lines |
| あたり / はずれ | a hit / a miss | the nigiri coin-guess |
| 待ったの設定 etc. | UNDO SETUP ... | 設定 = SETUP per the glossary, applied to the whole option list |

Name romanisations used (family first, per rulings; the ROM's own half-width kana tags
`ﾜﾔ ﾅｾ ｵﾁ ﾂﾊﾞｷ ｶﾄﾞﾜｷ` confirm the surnames): Waya Yoshitaka, Sumikoro Shinichiro,
Fukui Yuta, Nase Asami, Ochi Kosuke, Kadowaki Tatsuhiko, Tsubaki Toshiro, Fujiwara no Sai.

## Left Japanese on purpose

- Staff credits (真柴充 / 飯島良 / 冴木光二 / 本田敏則) - credits stay Japanese (decisions.md 11).
- 洪秀英 - no confirmed romanisation in the ROM (the half-width tag `ｽﾖﾝ` hints at a Korean
  reading); Japanese until the controller rules.
- The name-entry default name `コナミ` and the copyright/rules page (baked art, no slot strings).
- The wide result-line formats `　　　%-8s　RANK%s↓　　　%4d勝%4d敗%4d分` (slot `0x122E0`) and the
  per-screen result strings (`黒中押し勝ち` family, `0x0815A4`+) - unmeasured fields; they go
  in the batch that reaches a match-result screen cold.
