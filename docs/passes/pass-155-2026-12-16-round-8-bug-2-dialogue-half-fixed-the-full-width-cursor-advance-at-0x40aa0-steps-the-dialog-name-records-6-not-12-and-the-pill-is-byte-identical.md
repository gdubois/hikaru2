## Pass 155 (2026-12-16): round-8 bug 2, dialogue half fixed - the full-width cursor advance at 0x40AA0 steps the dialog name records 6 not 12, and the pill is byte-identical

## What happened
The user's round-8 report carried bug 2 on two surfaces: the entry pill (pass 154 fixed it -
the queue cave's X adjustment re-lays the remapped records at stride 7) and "name rendering
is still double the width of the rest of the text (for dialogues as an example)". The second
surface is the layout/dialog producer - a separate producer instance sharing the record shape,
whose records pass 153 measured stepping 12 px vs the body's 6 - and its pitch writer was
left UNPINNED by pass 154 (§21). This pass pins it and fixes it: the confirm dialog's name
line now lays out at the body's narrow pitch.

## What was pinned
Two sites in the layout routine (same function family; identical 6-byte prologue
`8e204000504400`):
- **0x4093A - the wrap-check pitch writer** (first half of this pass). The 10-byte pitch
  sequence is trampolined to the table-scan cave at 0x08FFFE00, which walks the 78-pair
  full-width->ASCII remap table (0x08E2246C - the same table e11's queue cave consults) and
  returns `(pitch+sign)>>1` for table-hit codes: the half-width path's exact rounding
  (0x40ACE-0x40AD2). Built and measured ALONE: inert for layout - the halving reaches the
  x+advance-vs-limit compare, never the records' X (the dialog still stepped 12). Kept, not
  the fix: it makes the wrap check's advance agree with the halved layout.
- **0x40AA0 - the full-width path's own pitch load** (the fix). The per-glyph cursor advance
  leaves this site in r0 and the cursor add lands at 0x40AA8; THIS writes the records' X
  byte. 8-byte window, old bytes verified against the base ROM before writing.

## The patch (patches/code_namepitch.tsv, 4 rows)
- Rows 1-2: the 0x4093A trampoline + cave 1 at 0x08FFFE00 (ROM offset 0xFFFE00, the very end
  of the text tail - corpus growth would have to consume 99.8% of the 310,136 B tail to
  collide, and the old-bytes assert fails loudly long before).
- Rows 3-4: trampoline `004b184739feff08` at 0x40AA0 = `ldr r3,[pc,#0]` (pool word at
  0x40AA4 - the 8-byte window is an exact fit) + `bx r3` + `.word 0x08FFFE39`; cave 2 at
  0x08FFFE38 = a byte-identical copy of cave 1. Branches are PC-relative and self-contained
  so they shift uniformly with the base; the table address is an absolute pool word that
  stays; only the return pool word changes (0x08040945 -> 0x08040AA9 = the instruction after
  the window). Codes with no table key exhaust the scan and keep the full pitch.
- Build green: 38 gfx stages + the text overlay; every drift/write-range assert passes.

## Proof (route tools/routes/name_alnum_confirm.txt: six W's typed -> START -> A -> confirm prompt)
- Dialog queue 0x0202FA90 WRAM, f1660 + f1722 (dumps + shots work/qa/namepitch2/): six
  0x8276 records, X = 44/50/56/62/68/74 (+ '.' at 80) -> stride **6** (pass 153 measured
  12). Line 2 "Is that OK?" X = 8..68 -> stride 6: the ASCII body was already at 6 on the
  half-width path - the name line now matches the body exactly. Y-constant per line (101/114).
- Pill queue 0x0202FFB8 WRAM, f1500: X = 131/138/145/152/159/166, stride **7**, code16
  0x0057 - BYTE-IDENTICAL to the pass-154 fix. No double-halving: the pill's X is re-laid by
  the e11 queue cave (pass 154); the 0x40AA0 site changes nothing on the pill's path.
- On-screen f1722: the composed prompt "Name: WWWWWW / Is that OK?" with the name line fused
  at body pitch (work/qa/namepitch2/Hikaru_no_Go_2__English__gba_f001722.png); the f1500
  pill is unchanged.
- Suite green under WSL: 546 passed / 12 skipped (after regenerating docs/text-index.md for
  the new e13 row). Battery green: baseline 26/26 rows match + kana 49 counts match - zero
  drift, as predicted (English dialogs are ASCII = half-width path, never hits the table;
  kept-JP kanji/kana codes have no table key and keep the full pitch).

## Scope / release
The layout producer's full-width path now halves the advance for codes that hit the remap
table; codes with no key (kanji, kana, punctuation outside the table) keep the full pitch.
Pill, keyboard, body text and kana untouched (the wide-kana ruling stands). The text-index
e13 row documents the stage (patches/code_namepitch.tsv). Unreleased: rides the next patch -
BPS + GitHub await the user's go, consistent with passes 152-154. RE record:
docs/re/name-entry-doubling.md section 22.