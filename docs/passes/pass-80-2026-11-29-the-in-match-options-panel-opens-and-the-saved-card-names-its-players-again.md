## Pass 80 (2026-11-29): the in-match options panel opens, and the saved card names its players again

Two closes, both from a live frame nobody had reached before.

**The in-match options panel is reachable and is almost painted already.** Route
`tools/routes/freeplay_options.txt`: the free-play prefix of `freeplay_game.txt` verbatim, then
SELECT (f6144) -> down x4 -> A at f7402. オプション is the action menu's left column 5th row, one
below the 中断 row `freeplay_quit.txt` stops at. The panel settles at f7650 (VRAM byte-identical to
f7900 over OBJ `0x400-0x1400` and BG2 `0x19800-0x1C000`). In-panel: up/down moves a cursor over the
2x2 pill grid, the bottom black bar prints that row's engine description, A toggles the pill (f9316).
The strip's tab words are **not** in the cursor ring and A on them is inert mid-match (left f7802, A
f8104/f8504 -> OBJ, BG2 and BG0/1 byte-identical at f8510/f8910): mid-match the strip is decoration.

One word was still Japanese: the BG title plate, **HG01 map `0x826468` + HG04 atlas `0x8264FC`**,
22x3 cells (176x24), every cell BG pal bank 1, JP ink x20-154 y3-19. Faces declared from the decoded
tiles: plate body 15 (pale yellow), JP word fill 11 (gold) + shading ramp 8/9/10 / 4/5/6/7, outline 3.
New `gfx_hg04plate` SPEC row `0x826468: ("Game options", 20, 3, 156, 21, 15, 11, 3)` in
`patches/gfx_freeplay_bars.tsv` (catalogue g16) - the same 176x24 capsule as the rules/support bars,
EN at 2x FONT4 = 96 px, JP shading blanked and repainted flat. Everything else on the screen shipped
long ago: tab words `0x8294F0`/`0x829670`, strip chrome copy `0x82B9E0` (live OBJ tile 0x194 == ROM
`0x82BA40`, byte-checked), GO! `0x829830`, ON/OFF (Latin in the JP ROM), corner tag `0x82596C`.
The four bottom-bar descriptions are engine text from table `0x6C6A90`, shipped in pass 32
(`BGM / EFFECT / SOUND / STONE SETUP`) - no plate row.

**Catalogue g18's leftover closes with no stage row:** the "4th strip copy", HG02 pair `0xCA99B4`
item 17 (OBJ slot 0x194), is a 512-byte **all-zero** run; items 9-20 blank tiles `0x148-0x1d4` and
none of the pair's 21 runs is live in OBJ VRAM at f6300 (menu) or f7900 (panel). A blanker, not art.

**The saved card's blank name rows were pass 32 leaving a reader behind.** The card composer
(routine `0x080358A4`) fills its five field buffers (`0x02029D74`, `%s` format `0x08081A14` via the
text setter `0x0807AFE5`) from a **whole-block copy of the match record `0x020280D4` kept at
`0x0202A064`** (pool base `sb = 0x0202A014`, block `r8 = sb+0x50`). Its two name rows indexed
`sb+0x74` / `sb+0x80` = record **+0x24/+0x30**. Pass 32's `patches/code_namechain.tsv` moved the
record's names to **+0xA0/+0xB0** and left those slots zero; the copy is layout-free, so the names
arrive at block+0xA0/+0xB0 and the composer reads dead slots -> `%s` gets an empty string, both rows
blank, stone markers and both `0` scores untouched. rankrec (its own 24-byte row array `*[0x02028CD4]`)
and the result panel (the e02 chain at `0x02020780+0x18/+0x28`) never touch this block, and this is
the module's only name `%s` site, so this one composer is the whole bug.
Fix: 4 two-byte rows, `patches/code_cardname.tsv` (stage after `code_namechain`), following the
relocated fields through the already-live `r8` (`sb+0x100` does not fit an `adds` imm8):
`0x080358D6/0x080358F6 mov r2,sb -> mov r2,r8`, `+2: adds #0x74 -> #0xA0`, `adds #0x80 -> #0xB0`.
Proof: `work/gfx/p80/final/name_pair_jp_en.png` - JP `進藤ヒカル / コナミ`, EN `HIkaru / HIKARU`,
everything else on the card unchanged; EWRAM `0x02029DAC = "Hikaru Shindou"`, `0x02029E1C = "HIKARU"`.
Pinned by `tests/test_code_cardname.py` (the stage applied to the base ROM, the two sites decoded).

Index: new row `e07` in `docs/text-index.tsv` (ranges `*`, status `shipped`). The title plate rides
g16, whose ranges are already `*`; g18's blanker needs no row.

Known limit, not a bug: the card's name row pixel-fits ~6 glyphs, so the full default `Hikaru Shindou`
draws as `HIkaru`. The full string is in the field; shortening the card's default (a slots-only copy
change) is the user's call, and so is what the CPU row should read (JP `コナミ`, now `HIKARU`).

`test_no_word_is_silently_clipped` gained a 2px allowance: with `fill != edge` the outline ring sits
1 px outside the typeset canvas, which is what the gold word does (the other bars are flat 3/3).

Build `4a50a68573f43a05566c62d8b8840eb4ca9b5488` (29 stages), smoke ok, battery 24 rows.
Not checked: how the panel *closes* (B/START never probed); whether the `0x830940/0x831680` run
family holds only pill chrome (objmap lists byte-identical candidates - irrelevant, ON/OFF are Latin);
the other card widgets (`0x080357E9`, `0x08035CD5`, `0x08035D15`) carry no name `%s` site.
