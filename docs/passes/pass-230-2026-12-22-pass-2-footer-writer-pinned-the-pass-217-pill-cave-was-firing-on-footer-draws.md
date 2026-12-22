## Pass 230 (2026-12-22): pass-2 footer writer pinned - the pass-217 pill cave was firing on footer draws

The run-1457 pass-2 writer of staging `0x020329B8-0x02032C00` is not
engine code. A single-step store trace of run 1457 (stepping from the
post-f1456 state, recording every store into the staging range)
attributed all 100 staging stores to one function: the shipped
pass-217 pill-unshear cave at `0x081BDA04` (`pc 0x1BDA90` row stores,
`0x1BDB40`/`0x1BDB7C` spill stores, helper `0x1BDBE4`), plus 8 printer
stager stores at `0x08042C08`. No store came from the printer's
`0x08042940` loop, `0x08040CBC`, `0x08042E20`, the `0x08039xxx`
handlers, `0x08022FA4`, or `0x0801E624`.

The cave's only gate was SAD == `0x020329B8` at the `0x08007316` hook.
On the champion entry screen the drawer visits that SAD at f1457 with
the six name entries holding the footer's first six characters
(`004E:9302 0065:930A 0077:9312 0020:931A 0047:9322 0061:932A` - "New Ga"),
so the cave re-rendered the band from those entries at 6 px pitch,
overwriting the printer's clean 8 px `NEW GAME` footer. Pass 1 was
clean at f1457; the cave's rewrite made f1458 read "N w Ga e". The
struct flips at run 1457 (`0x02031229` 1f->7f, `0x02031275` ffff->0000)
are a side effect of the footer draw, not a trigger: the cave fires on
every band SAD store, gated or not.

Discriminator, probed at cave entry (`0x081BDA08`, LR `0x0800731B`)
on every acceptance route: the name composer encodes slot k as
glyph-id `0x1983 + 7*k` (high byte `0x19`), footer text uses `0x93xx`,
and empty bands `0x0000`. `struct+8`/`+9` vary inside name entry
itself (1F/00 -> FF/1F as characters are typed) and do not discriminate;
the glyph-id high byte does, on all seven routes probed.

Fix: `tools/mk_drawerfix.py` re-assembles the pass-217 cave with a
gate after the SAD check - load entry 0's glyph-id, `lsrs #8`,
`cmp #0x19`, else restore via a local `.not_pill` trampoline (a direct
`bne .restore` is 260+ B away and keystone widens it to Thumb-2, which
this core breaks on; all instructions stay 16-bit). It emits
`patches/code_drawerfix.tsv` as the diff against the
`code_pillunshear.tsv`-applied cave, applied right after it in
`build.py`. Footer and empty-band draws now fall through to the
printer untouched; name-entry draws keep the 6 px synthesis.

Proof on scratch (build ROM + `code_drawerfix.tsv`, no `build.py`
run): champion f1457 and f1458 footers clean, f2200 clean; freeplay
and server f2200 clean; collection f3450/f3600 name pill clean;
quiz_choices f33150 A/B/C capsule clean; name_entry_type f1300
`WWWWWW` pill clean; options f2550 name pill clean. Pass 1 unregressed
(f1457 unchanged). Tests: `tests/test_drawerfix.py` (gate shape,
16-bit only, TSV diff) plus pill/footer suites - 17 passed.

Residual: the gate trusts the `0x19xx` glyph-id range for every
name-entry surface; a future composer variant with a different id
base would silently stop synthesising (blank band, not shear) and
would need the range widened. The parked unselected gender kanji
(decision 14) and collection top-pill JP plate are unchanged.
