## Pass 26 - name-entry mode buttons: the mode-2 bitmap blob (2026-11-26)

**The name-entry screen is not tile art.** Its PPU state at f1015 is `DISPCNT = 0x1740`: GBA
video **mode 2** - a 512x160 byte-per-pixel bitmap in VRAM `0x0-0x7FFF` that the engine blits its
art into, no BG/OBJ tiles in play (OBJ is off). Every earlier model of this screen was wrong:
painting the whole HG04 `0xF447D0` atlas payload (`0xB900` bytes) changes **0 px** of the frame,
and 736 of the 1,059 VRAM 64-byte blocks in the dump have no verbatim ROM source at all - they are
blit output, not tiles. The art instead lives in a **raw blob at `0x812000`-`0x81C000`**: 64-byte
tiles, one byte per pixel, indices 0-15 (`5` = pill face / 148 grey, `6` = face highlight / 198,
`7` = ink / 41, `1`/`4` = glyph anti-alias). A `0x40`-step fill sweep over that range -
`tools/gfx_blobpaint.py 0x812000 0x81C000 0x40`, one boot per tile, log kept as
`tools/nameentry_tiles.txt` - gives the whole tile -> screen-cell contract: 88 tiles map one-to-one
to one cell, the rest are shared background/trim art (multi-cell diffs) or unused.

| family (proven) | screen | what it feeds |
|---|---|---|
| blob `0x814240`-`0x814980` | name entry f900/f1015 | the three mode-button pills (`ひらがな` `カタカナ` `英数字`), 30 single-cell tiles, y112-127 x112-239 |
| blob `0x813580`, `0x8135C0` | name entry | the light-blue **selection ring** around the chosen gender pill (painting them moves only the ring - not the `男`/`女` glyphs) |
| HG02+HG05 pair `0x822FF0` (items `0x823030` 2 tiles, `0x823070` 4 tiles) | name entry | the `男` / `女` toggle glyphs + their pill trim, in the same tiles |
| blob `0x812600`-`0x8127FF` | name entry | the portrait (4x2 tiles, x88-119 y19-50) |
| blob `0x815000`-`0x81B800` | name entry | the kana grid (8 rows of cells) - the input method, kept Japanese |

**Painted.** `tools/gfx_nameblob.py` (new, 90 lines) repaints the blob words with the gfx_hg04plate
contract: box -> blank every pixel that is not the plate's own face index -> typeset centred with
the Japanese word's own ink index -> swap in place at the same size. Stage
`patches/gfx_nameentry_pills.tsv` (459 bytes, all inside `0x814240`-`0x814890`).

| JP | EN | box (screen px) | face / ink | style |
|---|---|---|---|---|
| `ひらがな` | HIRAGANA | 121,117 - 150,123 (29x6) | 5 / 7 | `gfx_font.FONT3` 3x6, 24 px |
| `カタカナ` | KATAKANA | 157,117 - 186,123 (29x6) | 5 / 7 | FONT3, 24 px |
| `英数字` | A-Z 0-9 | 194,116 - 221,124 (27x8) | 5 / 7 | FONT3, 21 px |

Copy: the three mode words take game 1's own button forms (`../hikaru/tools/gfx_labelpaint.py`
FACES: `HIRA KANA` / `KATA KANA` / `A-Z 0-9` / `OK`). The button faces here are 27-30 px wide and
6-8 px tall - one 6 px row only - so the two-line `HIRA`/`KANA` form does not fit; the JP words are
single 4-kana words, so the full `HIRAGANA` / `KATAKANA` at the widest style that fits (3 px caps)
is both faithful and the same width class as the shipped kana. `A-Z 0-9` is game 1's third face
verbatim. `OK` was already Latin in the shipped art; the `OK` bar is untouched.

**Left Japanese here on purpose:** the kana / katakana / keyboard grid (`0x815000`-`0x81B800`) -
that is the input method, its labels are functional, not copy - and the default name `コナミ`
(style guide), which the engine draws into the name box.

**Not painted, deferred with the recipe:** the `男` / `女` toggle (`BOY` / `GIRL`, the forms the
overlay already carries for the engine label pool at `0x811A4`/`0x811AC`). The glyphs live in HG05
pair `0x822FF0`, but a `--preview` of that pair shows the pill arcs baked into the *same* 4bpp
tiles as the kanji, and `gfx_hg05plate` rewrites each item's tiles whole - it would erase the pill
trim. The fix is a box-limited variant of that rewrite (blank only inside the ~11x11 glyph band,
typeset `BOY` / `GIRL` at `gfx_font.FONT4` into the 16x16 / 8x16 canvases). The mode buttons are
the copy that every player reads first, so they are shipped now; the toggle is one follow-up stage.

**Verified on the build** (`build/Hikaru no Go 2 (English).gba`, 10 gfx stages): the male state
(`tools/routes/name_entry.txt`, f900 and f1015) and the female state (new
`tools/routes/name_entry_female.txt` - the same cold route plus `left` `right`, which lands on the
girl portrait) both read HIRAGANA / KATAKANA / A-Z 0-9. Frame, keyboard grid, portrait, pill trim
and selection ring untouched: the frame diff is **459 px, bbox x[121,220] y[116,123]** at both
frames and in both gender states, i.e. exactly the three button faces - so `name_entry` flips
SAME -> DIFF (459 px) and the stage's write range `0x814xxx` is name-entry art only, no other
battery row can move. Palette-safe by construction: the only indices written are 5 and 7, both
already in the pill art.
