## Pass 10 - english batch 1 slot overlay (2026-11-25)

**`text/EN/slots.tsv` now carries 238 English lines**: 197 rows covering **18 of the 101 extracted
tables completely**, plus 41 slot overrides found outside the tables (code / record literal pools),
on top of the two phase-5 marker lines. Built with `tools/textins.py` into
`work/g2recon/batch1/scratch.gba` and proved cold on screen; no `build.py`, no `qa_shots.py`.

**Overlay convention learned** (written up in `docs/style-guide.md`): `textins.py` re-encodes every
line as cp932, so control codes are written as the glyph that maps to the byte - `↓` = `81AB` line
break, `①②`, `～`, `△`, `♪`, and the key-icon pictographs (`Д Е Ё З И`, `0x84xx`) stay verbatim in
front of the word they label. No escape tokens are invented. sprintf tokens (`%s`, `%2d`, `%3d`,
`%-8s`) are never touched.

**Off-table slots are reachable and cheap**: an aligned-u32 scan of the ROM for pointers whose target
is a string start in the low label pool (`0x080EEC`-`0x081D7C`) maps 432 pool strings to their
literal-pool slots (`work/lowpool_ptrs.tsv`, throwaway probe). The scan is what found the confirm
question at slot `0x3681C` (`%s%s　に決定します…`), all eight はい/いいえ button pairs
(`0x6C4550/4`, `0x6C7444/8`, `0x6D3250/4`, `0x6FE064/60`, `0x6F8A34/30`, `0x75C604`, `0x6DFFC4`,
plus the marker pair), the rank-record rows, and `通信エラー`/`しばらくお待ちください`.

**Field-width rule paid for in full**: the engine *silently drops* an over-long string instead of
wrapping it. The first pass put `%3d WINS %3d LOSSES %3d DRAWS` (29 columns) on the rank-record rows
and the whole row - and the career line - vanished from the screen; the JP string is 14 columns. The
short forms `W%2d L%2d D%2d` / `W%2d L%2d` / `D%2d` render. Same trap on the name-entry confirm:
`Your name will be %s%s.` wrapped mid-word ("k / un."), so it became `Name: %s%s.` Budget = the JP
string's own display columns (kanji counts 2), not the box width.

**Proof shots on the scratch** (`work/g2recon/batch1/`):
- `confirm_dialog.txt` f1010 - the dialog reads `Name: コナミ kun.` / `Is that OK?` with **YES / NO**
  buttons, one ↓ respected, cursor on the highlighted button (compare the JP `コナミくん　に決定します`
  / `よろしいですか？` and はい / いいえ). The default name stays Japanese on purpose.
- `rankrec.txt` f2650 - the four VS rows read `W0 L0 D0` and the right panel `W0 L0`; titles and
  portraits intact. Open item: the opponent name strings (`Shindou Hikaru`, `Sumikoro Shinichiro`)
  clip at the row field's right edge - the JP field is built for a 5-kanji name, English needs a
  wider field (layout pass) or a controller ruling on a short form.
- `title.txt` f330 - the copyright/rules page is **baked art**: the credits and © lines are not engine
  strings (grep: 集英社/小畑健/コナミ... have no NUL-terminated SJIS anywhere but the one pool `コナミ`),
  so it is unchanged and unharmed; credits stay Japanese (decisions.md 11).

**Translated (complete tables)**: `035D6C` (file messages, + pool partners), `682B28` (campaign stage
names - PROLOGUE / INSEI EXAM / PRO EXAM QUALIFIER / FINAL ...), `6873E4` (player names), `6875F8`
(mode names), `6C6A90` (19 match-setup option names), `6CF840` (11 SELECT-bar menu descriptions),
`6D1C30`/`6DF4F0`/`6DFFC8`/`6F01F0` (problem-course menus, LEVEL 1-10), `6B1440`/`6B1D80`/`6B1DA0`
(Hikaru's match lines), `6C4518` (rank-up voice + its YES/NO), `6D0470`/`6D049C`/`6D04E0`/`6D0524`
(66 nigiri lines - ① kept, あたり/はずれ = a hit / a miss).

**Remaining (83 tables, 907 rows)** - none of them renders on a proven screen yet:
- opponent dialogue, `0x6B0000`-`0x6D0000` cluster (28 tables, ~440 rows):
  `6B26A0 6B2EB0 6B37F0 6B4260 6B4BA0 6B53F0 6B5CC0 6B6570 6B6CE0 6B7450 6B7B90 6B8320 6BA730
  6BAE70 6BB5C0 6BBD10 6BC440 6BCB60 6BCB78 6BD2C0 6BD2E4 6BD9E0 6BE1C0 6BE910 6BF7A0 6BFF10 6C0700
  6C0E70 6C1580 6C15AC 6C1CA0 6D7B28 6DE454` (+ `6F74C4` effect-label names)
- match/choice menus: `75C618`, `75C640` (21 rows - lobby/go-parlour choices)
- tutorial + engine analysis, `0x750000`-`0x780000` (48 tables, ~340 rows): `75D120 75D8A0 75DFF0
  75E460 75F3A0 760770 760E20 762000 763640 764040 764A00 764E00 765490 7661E0 768D10 769C60 76B400
  76C0D0 76CFE0 76DB40 76E970 76F070 76FE40 770740 771600 771CC0 772EA0 7736F0 774460 774D20 775990
  7760D0 7769B0 777180 777BB0 7781A0 778930 779600 77A230 77AEE0 77BB10 77C730 77D450 77E2A0 77F0B0
  77FDE0`, plus `7BEC10` (life-and-death status words)
- deliberately-left classes (see `docs/style-guide.md`): staff credits, 洪秀英, the default name, and
  the unmeasured result formats (`0x122E0` `%4d勝%4d敗%4d分`, the `黒中押し勝ち` family) until a
  match-result screen is reachable cold.

Gate: `python3 -X utf8 tools/check.py` green with the overlay in place.
