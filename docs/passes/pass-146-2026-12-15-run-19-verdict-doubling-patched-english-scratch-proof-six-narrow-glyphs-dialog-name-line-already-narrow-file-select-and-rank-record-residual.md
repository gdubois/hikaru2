## Pass 146 (2026-12-15): run 19 verdict - doubling-patched English scratch proof: six narrow glyphs, dialog name line already narrow, file-select and rank-record residual

Run 19 (NarrowRemap18) resumed with the shipped-English-ROM scratch
`work/nameremap/scratch_en19.gba` = `build/Hikaru no Go 2 (English).gba` copy + the
queue_hook pokes. The run-18 residuals (6-glyph scope, dialog leg, save/reload leg)
close here except the file-select and rank-record name fields.

**Pre-poke asserts on the English ROM (all green, do not assume next time either):**
site 0x08043254 = `fd f7 cc fd` (bl 0x08040DF0) byte-identical to Japan; producer
0x40DF0-0x40FC0, measure window 0x40D00-0x40D90, dispatcher 0x43234-0x43260 all
byte-identical; the only composer-region diff (0x36F80-0x37010, 4 bytes) IS the
doubling patch. Cave run 0x0816AC88 (+390B) and table region 0x08E2246C (+7776B)
still all-zero with 0 literal xrefs ROM-wide (the text overlay tail 0xFB4488 and the
33 gfx stages did not touch them). Pools 0x086880B4-0x0868374 identical -> the 78
pairs table transfers unchanged.

**Gate:** zeroed-table no-op on the English scratch = pixel-identical to the UNPOKED
English ROM at f1400 on name_alnum6. Green.

**Proof set on the real-table English scratch:**
- 6-glyph entry (name_alnum6, f1400): pill renders SIX narrow body-font glyphs
  (XXXWWW) + cursor cell, no truncation - the doubling patch gives the 6 slots and
  the remap gives the narrow glyphs. Diff vs base = pill band + keyboard highlight.
- Dialog leg (name_commit6): frame map pinned - typed by ~f1274, OK light
  f1314-f1344, dialog opens ~f1414, name line visible f1440-f1500, accept f1506,
  transition flash f1530-f1580, menu by ~f1650. The confirm dialog's name line
  ("Name: WWWWWW.") renders NARROW on BOTH the patched and the UNPOKED ROM,
  pixel-identical between them at f1460 (diff = pill band only). The dialog name
  field was already narrow on the English ROM and is NOT a queue consumer at draw
  time (base queue = wide codes, patched queue = narrow codes, dialog pixels equal).
  => pill narrow + dialog narrow = CONSISTENT; no second hook needed. Run-18's
  "dialog stays WIDE by design" framing is VOID (banned per banner pattern in
  pass-145 + addendum 17).
- Kana leg (name_entry.txt, f1400): glyph pixels identical to base - kana wide by
  ruling. The only diff = 82-98 px of BOY-pill ring anti-alias shades: a 1-frame
  blink-phase drift caused by the hook's per-press cycle cost. Harmless (blink
  phase, not glyphs), recorded so a future no-op gate on a cycle-sensitive route
  is not misread as a render change.
- Overflow guard (name_overflow7_confirm, f1800): pixel-identical to base - the
  7-char overflow with the remap live corrupts nothing; the pass-124 f1 halfword
  guard behavior is unchanged (save side untouched by this form).
- Save side: unchanged by design (confirmed buffer stays wide). r15.sav (wide-code
  save from run 15) boots and runs on the patched scratch without corruption.

**Residuals (named, not closed):**
- File-select name field and rank-record name field UNOBSERVED. reload_load with
  --sav lands in name entry at f1300/f1600 on the English ROM (route's menu
  navigation misfires with a save present); rankrec with --sav misfires the same
  way (f2450 = keyboard, base included - pre-existing route/sav interaction, not a
  regression); the composite route (name_commit6 + reload_load menu segment)
  landed on the Campaign menu at f3700. Risk named: if the file-select renderer is
  the WIDE printer over the wide save codes, patched builds show pill-narrow +
  file-select-wide (base showed wide+wide). Bounded follow-up if Main wants
  closure: a save-creating route (none exists in tools/routes/) or a corrected
  menu->LOAD navigation frame map.
- The 1-frame blink drift above.

**Verdict: the queue-level code16 remap ships-shape proven on the doubling-patched
English scratch for entry + dialog + kana + overflow; file-select/rank-record name
fields residual; NOT shipped (no build/ship until Main/user calls it).**