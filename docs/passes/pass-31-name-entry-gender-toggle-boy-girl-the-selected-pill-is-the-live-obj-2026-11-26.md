## Pass 31 - name-entry gender toggle: BOY / GIRL, the selected pill is the live OBJ (2026-11-26)

**The pass-26 tail item is closed.** The `男`/`女` toggle pills are now `BOY` / `GIRL`, painted
box-limited so the pill arc/trim baked into the same HG05 tiles survives. They were the only
Japanese words left on the name-entry screen.

**Two pairs, not one.** Pass 26 recorded pair `0x822FF0`; the screen has a second one:
`0x822FF0` is the **male** pill (cap item `0x823030` 8x16 + body item `0x823070` 16x16) and
`0x8230F0` is the **female** pill (`0x823130` + `0x823190`). All four items sit contiguous at
`0x822FF0`-`0x823210` - between the name-chain code pair (`0x822D90`, pass 15) and the menu-bar
family (`0x823210`+, pass 19) - which is why the bank is loaded from boot on. Each item bakes its
half of the pill (face index 0 under the object's OBJ attribute palette, plus the arc) and the
~11x11 glyph band rides rows 4-14 of the body item, so `gfx_hg05plate`'s whole-item rewrite had to
stay out.

**Attribution, and pass 26's mode claim corrected.** `DISPCNT = 0x1740` decodes mode 0, BG0-BG3
**and OBJ on** - pass 26's "mode 2, OBJ off" came from the `ppu_regs` bus-view the tool itself
warns about. `tools/regscan.py ROM --route tools/routes/name_entry.txt --frames 1015
--dispcnt-bit OBJ` moves 839 px (both pills, the name box, the portrait ring); `tools/objmap.py
--runs` decodes the live OAM at f900/f1015/f1060; `tools/gfx_pairscreen.py` on f1015/f1060 VRAM
dumps shows pair `0x822FF0` half-live at f1015 (body tiles at VRAM `0x13F80`/`0x14000`) and
`0x8230F0`'s body live at f1060. The paint itself is the proof in both directions: with the male
pair painted, exactly the selected pill moves (52 px at x[41,51] y[30,37]) at f900/f1015 and
**0 px** at f1060; with the female pair painted it is the mirror (60 px at x[58,71] y[30,37] at
f1060, 0 px at f1015). Sentinel sweeps over the blob `0x812000`-`0x81C000`, the chain pairs and
the entry-bar family move 0 px on either pill box - the **unselected pill has no verbatim-ROM
carrier** (runtime-composited, or a stale copy), so the stage repaints selected-state pills only,
which is exactly what the screen displays. Both pairs load in every menu/boot/title probe (guards:
0 px at f330, f2100, f4400 whole-frame), so painting both never leaks onto another screen.

**Pipeline.** `tools/gfx_hg05plate.py` grew `TOGGLES` (same tuple shape as `SPEC`) selecting a
box-limited band rewrite: only the body item's band columns re-encode, every other byte of both
items is kept verbatim; unused glyph columns are zeroed (index 0 under the OBJ attribute palette
is the pill face - `gfx_nameblob`'s blanking trick on a new canvas) and the glyphs use the pair's
own shipped ink/outline indices 7/6. GIRL's 14-px word bleeds two columns into the neighbouring
cap tile; that tile's `女` remnants are cleared there too (its arc sits outside those columns -
without the clear, R-like smears and a stray bottom bar sat on the pill's left edge). Along the
way `typeset` lost a centring bug: `advs` includes the last letter's trailing advance, so every
word sat one unit right of centre - the shipped `SPEC` bars re-paint byte-identical after the fix
(the pair tests pin them, so nothing regressed).

**Copy.** BOY / GIRL - game 1's shipped tokens `0x687410`/`0x687414` (g1's own buttons print the
same words; the tokens are here in ROM's label pool). 5x7 house caps: BOY 12 px, GIRL 14 px in the
14-px band; both read cleanly 1x - `work/gfx/g21/shot_en_f1015.png`, `shot_en_f1060.png`
(plus `zoom_toggle_*.png` crops).

**Stage / tests / battery.** `patches/gfx_nameentry_gender.tsv` (320 B in 2 runs:
`0x823070+0x80`, `0x823130+0xC0`), wired as the 10th gfx stage; catalogue row `g01` restaged with
the new ranges and the 男/女 -> BOY/GIRL mapping. `tests/test_gfx_hg05plate.py` runs over
`SPEC ∪ TOGGLES`: in-place, new values inside each pair's JP nibble set, changed bytes inside the
pair's run window, and shipped-stage agreement. Battery expectation for the coordinator:
`name_entry` keeps the pass-26 459 px at f900/f1015 but the bbox grows x[121,220] y[116,123] ->
x[41,220] y[30,123] (+52 px BOY band at x[41,51] y[30,37]); the female-state shot
(`name_entry_female.txt` f1060) gains 60 px at x[58,71] y[30,37]; no other row moves (both pairs
load at boot/title/menu, guarded 0 px there).
