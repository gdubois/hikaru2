## Pass 28 - english batch 4: the match-result screen and the whole low band speak English (2026-11-26)

### Scope
The last deferred class - everything below `0x100000` (style guide "Left Japanese on purpose",
final bullet; the pass-25/27 tallies called it **172 open rows / 19 streams**). Measured on the
cold match-result screen, then translated inside those budgets. **152 rows appended to
`text/EN/slots.tsv`**; the band holds 187 `inline` rows in 21 stream TSVs (19 of them had open
rows), 15 of which batch 1 had already shipped. The 172 plus one literal this pass found
(`0x016EEC`) is the 173 the draft enumerator reported.

### The result screen decoded (`work/res28/`, `tools/routes/freeplay_resign.txt`)
Cold boot -> `warp_menu` poke `800:0x0202A9A8:6` -> フリー対局 -> ニューゲーム -> one move ->
SELECT -> 投了 (f7000) -> 対局終了の確認 A -> the result panel at **f7800**. Every visible field:

| panel field | slot | JP | EN | cells JP -> EN |
| --- | --- | --- | --- | --- |
| top bar (mode name) | `0x00EA04` | `フリー対局` | `FREE GAME` | 8 -> 9 (bar ~16 cells, centered) |
| winner row, name | `%14s` literal `0x017018`, fed by the match record | `進藤ヒカル` | `Shindou Hikaru` (name table `0x6873E4`) | 8 -> 14 (see Open) |
| stone rows, dash | `0x017184` | `───` | kept JP (3 cells, unchanged) | 6 -> 6 |
| move count | `0x016EEC` - a pointer literal *outside* the extracted stream `016EF4` | `%4s手` (`1手完`) | `Move %4s` | 7 -> 8 |
| winner word, colour | `0x017020`/`0x017058`/`0x0170AC` | `黒` | `B ` | 2 -> 2 |
| winner word, type | `0x01705C` | `中押し勝ち` | `+Res` | 10 -> 4 |
| score line | - | `SCORE -1080` | baked art, no slot | - |

The result-word pool is stream `016EF4` (23 rows): six `黒`/`白` colour words, the win/loss words
(`中押し勝ち`, `時間切れ負け`, `勝ち`, `引き分け`, `持碁`), the margin pieces (`%4s目`, `目`,
`半目`, `目半`) and the komi strings. `02DC8C` / `0357E0` hold the same results as **one string**
each (`黒中押し勝ち` -> `B +Res`), which is what the record/list screens print. The wide standings
row the style guide deferred sits at slot **`0x013FE4`** (not `0x122E0`, which is the `Fill dame`
action line): `　　%-8s　RANK%s↓　　　%4d勝%4d敗%4d分` -> `%-8s RANK %s↓W%4d L%4d D%4d`.
Four batch-1 standings rows were over their JP proxy and were re-fitted here: `RANK %2d` ->
`#%2d` (`0x1BA74` `0x1CC38`), their padded siblings keeping the JP's own U+3000 padding.

### Two engine rules this pass found - both now tool-enforced
1. **Halfword alignment.** `textins` packs the overlay into one cave back-to-back. A fragment
   whose slot points at an **odd** ROM offset is silently *dropped* by the panel printer: `s14`
   at `0xFF0757` disappears, the same bytes one later at `0xFF075C` render (`work/res28/vE`,
   `vG`). `insert()` now steps past an odd offset before every string (+1 byte each, ~3.5 KB of
   the 48 KB `0xFB4488` tail - the run still wins by a mile). Pinned in `tests/test_textins.py`.
2. **First-fragment length.** The winner line is drawn as two fragments (`%s%s` at `0x080D44`,
   code `0x08017028`-`0x08017048`: colour into r1, type into r0). The first fragment is copied in
   halfwords, so a **1-byte** first fragment swallows the second: `B` + `+Res` draws `BB`,
   `BK` + `+Res` draws `BK+Res` (`vL` vs `vK`). The JP colour word is 4 bytes, always even, so
   this never shows in Japanese. The English colour word is therefore `B ` / `W ` **with its
   trailing space**, and `read_overrides` / `enwidth.audit` stopped stripping the value's own
   spaces (`strip()` ate them; the parser now cuts only the newline). Pinned in both test files.

Copy for the composed line, in the engine's own order (colour, margin, win word):
`B +Res`, `B Time loss`, `B  1 pt win`, `B .5 win`, `W Draw` - g1 says `%s +Res` (0x67b94),
`%s +%d` (0x67bf8), `%s +0.5` (0x67c04), `Draw` (0x67374) as *one* string; game 2 splits the same
line into fragments, so the win word became its own row (`勝ち` -> ` win`). `時間切れ負け` ->
`Time loss` has no g1 row to copy.

### Proof on the scratch
- `en28e` / `en28p` (= overlay + `patches/code_rankname.tsv` applied by hand) f7800
  (`work/res28/en_e_z4.png`): `FREE GAME` header, `Move 1`, **`B +Res`** right-aligned on the same
  edge as the JP's 12-cell line, `●――` / `○――` rows untouched, `SCORE -1080` art untouched.
  No clip, no overflow, no glyph collision.
- rankrec f2450 (`work/res28/rr_rows.png`): the VS row reads `Shindou Hikaru` at pass 17's patched
  14-char width and its record row prints `W  0 L  0 D  0` from `0x2DC8C`.
- Second win type: **not reachable cold** - the freeplay setup screen takes no value change from
  this route (its A press *is* GO!, and the extra presses derail the resign flow; four route
  variants tried, `r_color`, `r_color2`, frames to f10300). `W +Res` shares the proven slots,
  budgets and printer with `B +Res`, and the single-string record rows (`0x02E368`, `0x035BA4`)
  carry it into the record screens.

### Coverage and the sanctioned remainder
166 of the band's 187 rows now carry English (15 pre-existing + 152 new). The **21 rows without an
EN line** are the `LOW_KEEP` list in `tests/test_enwidth.py`, with the gate asserting that set
exactly: 12 pure format/padding strings the engine composes itself (`%s%s↓`, `%s(%s)%s↓`,
`～%2d/%2d`, `VS　%s　`, the U+3000 pads, `%8s    ‥%2d`), and 9 rows kept JP by ruling - the
full-width digit tables `0x011FFC`/`0x0434AC`, the single digits `0x080FD0/4/8`, the stone-row
dash `0x017184` `───` and `0x035ACC` `－－－－－－`, and the name-entry keyboard palette `0x036FE0`
(kana) / `0x03707C` (symbols), which belong to the name-entry art pass. With this pass the JP left
in the overlay is the 35 kept-JP label-pool rows of `687404` (plus the 40 `6D7774` stubs).

### Gates
`tools/check.py`: 101 passed / 12 skipped, including the two tests added here -
`test_low_band_result_words_within_budget` (0 over-budget in the band **and** the remainder set
asserted exactly) and `test_result_fragments_align_and_keep_their_spaces`. `tools/textins.py`
rc 0 over the whole overlay. `enwidth`: 121 pre-existing flags over `0`-`6DFFFF`, **0** in the low
band. Control/format token audit over the band: 0 mismatches (after restoring `0x011D9C`'s
trailing `↓`, which the JP carries). `g1align` untouched: the new result words are g1's
`+Res` / `Draw` / `.5` family; `Time loss` has no g1 counterpart (logged above).
JP-vs-EN shot diff of the result screen: the changed pixels are the header, the winner word,
the move-count line and the name row - the stone dashes, the capture-atlas art and the score line
are byte-identical.

### Scratch
`work/res28/`: `mk_draft28.py` (enumerator + copy table + self-checks), `append28.tsv` (the 152
rows), `base28.tsv` (pre-pass `slots.tsv`), `en28{,b,c,d,e}.gba` and `vD`-`vM` (the fragment-drop
bisect), `en28p.gba` (overlay + rankname patch), `en_e_z4.png` / `rr_rows.png` / `bisect_*.png`
(the proofs), `ram7800.bin` (the record dump), `jp_result_z4.png` (the JP panel).

### Open
The result panel's **winner row bleeds**: the match record holds `name[13]` at +8 (RAM at
`0x0201B7B0`: u32 id, `Shindou Hikar`, `01 01 00`, next record), and the panel prints it with
`%14s`, which is a *minimum* field width - a 14-byte English name has no NUL, so the read runs on
into the next field (`Shindou Hika` + junk). Pass 17's `patches/code_rankname.tsv` moved the
fields of the *rankrec* array only; the match-record array needs the same trick, or the two 14-char
name rows (`Shindou Hikaru`, `Waya Yoshitaka`) stay at 13. Not a copy problem: JP fits at 8 bytes.

`tools/g1align.py` sees 12 shared JP strings and the same 2 sanctioned full-name rows as before - and
those two rows carry the fix in g1's own wording: game 1 prints `進藤ヒカル` as `Shindou H` and
`塔矢アキラ` as `Touya A` in its name list. Abbreviating the two 14-char rows here (reversing the
full-name ruling) would clear the match-record bleed with no second engine patch; the ruling is the
coordinator's call, so it is reported, not applied.