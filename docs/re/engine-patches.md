# Engine patches (game 2)

Code patches go through the same stage machinery as gfx: one TSV row per patch
(`file_offset<TAB>old_hex<TAB>new_hex`, equal lengths, drift-asserted by `build.py`,
shape-checked by `tests/test_stage_shape.py`, write-ranges audited by `tools/audit.py`).
Code offsets are file offsets; the GBA image base is `0x08000000`, so file `0x2D898` is
ROM `0x0802D898`. Disassembly: `python3 -X utf8 tools/disasm.py ROM 0x2D898 0x40`.

## `patches/code_rankname.tsv` - rankrec (成績管理) opponent name, 13 -> 14 chars (pass 17)

**Symptom** (`work/qa/shots/rankrec_en.png`, f2450): `Shindou Hikar`, `Waya Yoshitak`,
`Sumikoro Shin` - and a star-shaped junk glyph after the 13th character on the rows whose
row index is not 0.

**Where the cap lives.** Not in the text composer: the HG05 label composer
(`0x08007FC0`, glyph-run DMA at `0x08041E40`) prints the string it is handed until the NUL,
with no per-field cell limit. The limit is a *record layout* in the rank-records module:

- `0x0802D780` builds the screen's row records: a 24-byte array reached through the pointer
  at `0x02028CD4` (17 rows, `r7` = row/opponent index, `r8` = array index, `r5 = 24*r8`).
- `0x2D878` loads the name pointer table base `0x086873E4` (4-byte entries - the same table
  `text/EN/slots.tsv` rows `0x6873E4`-`0x687400` repoint), `0x2D880 bl 0x7b0b8` is `strlen`,
  `0x2D89A bl 0xa460` is `memcpy(record + 24*i + 8, name, strlen + 1)`.
- Record layout: `+0x00..+0x03` = the previous record's L/D halfwords (its `+0x18`/`+0x1A`
  fields straddle into this record), `+0x04..+0x07` unused, `+0x08..+0x14` = the name
  (13 bytes), `+0x15` = opponent id (`strb r7,[r0,#0x15]` at `0x2D8A2`), `+0x16` = wins,
  `+0x18` = losses, `+0x1A` = draws.
- So the `strb` of the id byte landed **inside** any name longer than 13 chars: the copy
  wrote `Shindou Hikaru` correctly, then the id store overwrote the `u`, and for ids `!= 0`
  the id byte itself became a glyph. Measured in RAM at f1793 (the fill frame): writes at
  `0x0200D9C0+` from `0x0800A46C` (the memcpy byte loop) followed by `0x0802D8A6`.
- Draw side (`0x0802DBE4`): the name is handed to the text formatter `0x0807AFE4` through
  the format string `0x08081480` = `"%s\x81@\x81@\x81@"` with `%s` = `record + 0x08`
  (`adds r0,#8` at `0x2DC5C`); the counts come from `record+0x16/+0x18/+0x1A`
  (`movs r5,#0x16` at `0x2DC44`) into `0x0808146C` = `"%3d勝 %3d敗 %3d分"`; the id is read at
  `0x2DC76` (`ldrb r0,[r0,#0x15]`) into the row-id array at `0x02028D88` (portrait select).
  Everything downstream copies until NUL, so fixing the record propagates: at f2450 the name
  appears in six EWRAM copies (`0x0200D9C0`, `0x0200DE28`, `0x0200E038`, `0x0202791C`,
  `0x02027994`, `0x02028EE8`), all of them truncated by the record, not by their own lengths.

**Field width (measured on the battery shot).** The name starts at x=48 - the same cell the
JP name uses (`進藤ヒカル` / `伊角慎一郎` ink x=48..117, i.e. 5 kanji = 70 px) - and the row
portrait object's black frame starts at x=120, so the drawable run is 72 px. The engine's
proportional Latin font advances 3-10 px per glyph (13 chars of `Shindou Hikar` = 63 px,
13 chars of `Waya Yoshitak` = 91 px), so **14 characters (~66-70 px) is the safe cap**;
19 characters (`Sumikoro Shinichiro`, ~92 px) does not fit the row at this font at all -
that remainder is a text-side choice, not something this patch can buy.

**The patch** (five 2-byte edits, all length-preserving):

| file | old | new | effect |
|---|---|---|---|
| `0x2D898` | `0132` `adds r2,#1` | `0e22` `movs r2,#0xe` | copy a fixed 14 bytes: the name now ends at `+0x15`, and the copy can no longer spill past the field |
| `0x2D8A2` | `4775` `strb r7,[r0,#0x15]` | `0771` `strb r7,[r0,#0x04]` | opponent id moves into the record's unused bytes |
| `0x2D8B0` | `c882` `strh r0,[r1,#0x16]` | `c880` `strh r0,[r1,#0x06]` | wins moves with it, freeing `+0x15..+0x17` for the name |
| `0x2DC44` | `1625` `movs r5,#0x16` | `0625` `movs r5,#6` | the count display follows the wins field |
| `0x2DC76` | `407d` `ldrb r0,[r0,#0x15]` | `0079` `ldrb r0,[r0,#4]` | the portrait selector follows the id |

The name field stays at `+0x08`, so no name reader moves. A 14-char name is not
NUL-terminated by the copy itself; it terminates on `+0x16`, which the patched code never
writes and which the record block holds as 0 (verified in the f2450 dump after the patch).
Over-long names (only `Sumikoro Shinichiro`, 19) cut cleanly at 14 = `Sumikoro Shini`, with
no junk glyph.

**Side-effect scan.** The record array's pointer literal (`0x02028CD4`) is loaded at 16
sites, all inside `0x2BB18`-`0x2E008` (this screen's module). Scanning that range for
`+0x14..+0x17` accesses (immediate and `movs`-indexed) leaves exactly the four sites in the
table above that touch the records; the other hits (`0x2DE3C`, `0x2DE8C`, `0x2DF32`,
`0x2E104`, `0x2F046`) address different structs (different strides, no name at `+0x08`).
The unconditional 14-byte copy also reads past short table entries (e.g. `Nase` shows up
after `Fukui Yuta\0` at `0x0202DA13`) - those bytes sit after the NUL and are never drawn.

**Proof.** Cold replay of `tools/routes/rankrec.txt` on `work/engine/rankname/scratch.gba`,
frame 2450: `Shindou Hikaru`, `Waya Yoshitaka`, `Sumikoro Shini` (clean cut), `Fukui Yuta`;
portrait column untouched. Before/after sheet: `work/engine/rankname/before_after14_x5.png`.

## e02 (pass 29) - the result panel's two name rows: record chain, not cell count

The cold result panel (`0x02020780`, composer `0x08016D48`) holds each name in a **16-byte**
field (`+0x18` winner, `+0x28` loser) and prints it with `%14s` at `0x08017114` - minimum
width, no maximum - so a name that is not NUL-terminated inside its own field walks into the
next field (`Shindou Hika` + `コナ` = the winner field, `コナミ` = the loser field). The panel
therefore *can* draw 14 characters; the names never arrive that long.

The chain, each hop a fixed field followed by the next field's write:

| hop | block | name field | cap | writer / reader (ROM) |
| --- | --- | --- | --- | --- |
| 1 freeplay list | `0x0201B708`, stride `0x14` | `+0x04`, 13 B | 13 | flag byte at `+0x11` clobbers char 14 |
| 2 match block | base literal `0x02020884` | `+0xC4` / `+0xD0`, 12 B each | 12 | strcpy `0x0801812A`, `0x08018158`; reads `0x08017AA6`, `0x08017AB0`; setter call `0x0800E990`, `0x0800E9A8` |
| 3 match record | `0x020280D4` (0xDC) | `+0x24` / `+0x30`, 12 B each | 12 | `0x08029044` set, `0x0802906C` get (callers `0x08016EAC`, `0x08016F00`, `0x029C74`) |

Hop 3 is patchable exactly like pass 17 - move the two fields into the record's dead tail and
let the whole-record copies (0xDC, `0x080292EC`/`0x08029304`) carry them: four `adds` immediates
(`0x2904E 24->A0`, `0x29056 30->B0`, `0x29074 24->A0`, `0x2907A 30->B0` file offsets);
`R+0xA0..R+0xBF` is zero in every EN and JP frame dump and referenced nowhere. Verified on
`work/g2recon/rp/scratch.gba`: the names land at 0x02028174/0x02028184 and the panel reads
them from there. **Not shipped as `patches/code_resname.tsv`**: with only hop 3 widened the
screenshot is unchanged, because hop 2 has already cut the string to 12 characters, and hop 2's
block has no room for a 30-byte name pair (`+0xC4..+0xDB` = 24; `+0xDC` and the params at
`+0xE0` are live, and 0x02020978 onward is inside the 0xE4-halfword save copy at `0x08019002`).
A complete fix needs hop 2 to name its pair in fresh EWRAM (or a save-block change) plus hop 1's
stride-preserving repack; decision handed to the coordinator. Full decode: pass 29.

## e03 (pass 32) - `patches/code_namechain.tsv`: the result panel's name pair, hops 2 and 3

e02's table said hop 2 is the block at `0x02020884` (`+0xC4`/`+0xD0`, 12 B). That pair is written and
clipped but never drawn. The pair the setter writes and the composer prints is in the **match struct
`0x020200A0`**: name1 at `+0x50`, name2 at `+0x5C`, 12 bytes each, so a strcpy into either stopped
one byte short of a 12-character name and the composer (`%14s` at `0x08017114`) walked into the next
field. Fix, in the module that owns the struct (pointer literals only at `0x0800CC9C`-`0x0800EC18`):
name1 keeps `+0x50` and grows to `+0x5E`; name2 moves to the dead gap at `+0x40` (`+0x30..+0x4F` is
zero in every dump of the struct and no `adds` in the module computes an offset inside it). Keeping
name1 in place leaves its chained computes (`+0x50`+`0x90` -> `+0xE0`, `+0x50`+`0x8C` -> `+0xDC`)
valid; the three that read `+0x5C` are retargeted, two of them only in their *second* leg:

| site | before | after | note |
| --- | --- | --- | --- |
| `0xE94E`, `0xE95A` | `adds r0,#0x5C` | `#0x40` | the two name2 writers |
| `0xE98A`, `0xE9A6` | `adds r0/r1,#0x5C` | `#0x40` | the setter-call sources |
| `0xCE18`, `0xCE3E`, `0x0CED2` | `adds r2,#0x5C` | `#0x40` | composer label slots (`sp+0x68`) |
| `0xCE2C` | `adds r2,#0x0C` (from `+0x5C`) | `#0x28` | still lands on `+0x68` |
| `0xCE4C` | `adds r2,#0x84` (from `+0x5C`) | `#0xA0` | still lands on `+0xE0` |
| `0x0CE88` | `adds r2,#0x33` (from `+0x29`) | `#0x17` | chained `+0x29+0x33` = `+0x5C` -> `+0x40` |

Hop 3 is the record (`0x020280D4`, 0xDC) pair: `0x2904E 24->A0`, `0x29056 30->B0`, `0x29074 24->A0`,
`0x2907A 30->B0` move it into the dead `+0xA0`/`+0xB0`; the record pointer literal occurs only inside
the record module (37 sites, `0x28FA8`-`0x29784`) and the whole-record copies (`0xDC` at `0x292EC`,
`0x29304`) are layout-free, so no other consumer exists.

**Side-effect scan.** After the stage: no `adds #0x5C` remains in the match module and no
`adds #0x24`/`#0x30` in the record module; `#0xA0`/`#0xB0` appear exactly at the four patched sites.
The struct's other field offsets (`+0x0C`..`+0x2C`, `+0x33`, `+0x36`, `+0x37`, `+0x50`, `+0x68`,
`+0x84`..`+0xE0`) are untouched. Saves are unaffected: the saved record stores the two *ids*, not the
name strings (no record name appears in SRAM after a survival save), and both block copies that carry
these blocks are verbatim (`0x08019002` copies `0xE4` halfwords between pointer slots; the record
travels as 0xDC copies), so the moved fields ride along and the writers re-run every match.

**Proof.** f7800 of `tools/routes/freeplay_resign.txt` on `work/namechain/scratch.gba`: `Shindou
Hikaru` and `コナミ` whole on the two rows, dashes and `SCORE -1080` intact; struct `+0x50`/`+0x40`,
record `+0xA0`/`+0xB0` and panel `0x02020780+0x18`/`+0x28` all hold the pair. Booting with a save
file present (`--sav`) reproduces the same shot. Battery: rankrec f2450 and freeplay f2200 byte-
identical to the recorded EN shots (5249/3178 unchanged), freeplay_resign f7800 `2113 -> 1936`,
freeplay_game f6200 `394 -> 341` (the in-match plate's junk glyph after the clipped name is gone;
that box is now byte-equal to JP). Hop 1 (the `0x0201B708` list) is **not** patched: its record is
`u32 rating + name[13] + 3 bytes` = the stride exactly, it is the EWRAM image of a SRAM save block
(loaded by `0x08007A7FC` and checksummed at `0x0800114A`), and no proven screen draws those names.
Full decode: pass 32.

## e04 (pass 36) - `patches/code_honorific.tsv`: the story printer's ①/② name tokens and half-width pool text

**Symptom** (campaign story, `tools/routes/campaign_story.txt` f4720/f4950): the blue bubble
prints `play コナミΞun.` where the script says `play ①②.` — the JP pool suffix 「くん」 was replaced
by the EN `" kun"` (pool slots `0x687428`/`0x68742C`, `text/EN/slots.tsv` rows 19-20), and the
suffix came out as one 12-px cell with no tile, then `un`. The same pool string packs correctly in
the name-confirm dialog (`docs/re/ramwp.md`, `work/campaign/conf_ram_f950.bin`), so the defect is
the story printer's token expander, not the string.

**Where the loop lives.** The routine `0x08040744`-`0x08040BA0` (`push {r4-r7,lr}; push {r5,r6,r7}`
at the head, epilogue at `0x08040B86`) lays one string out into pass-30's layout buffer: r0 = the
printer object, records at `object+0x10`, i.e. `0x0202FA78` for the campaign bubble (watchpoint on
the record `0x0202FB4C` at f4725 hits `strh r1,[r6]` at `0x08040A9A`, LR inside the routine).

- loop head `0x08040B28`: source = `[sp,#0x58] + sb` (`sb` = byte offset), exits on NUL / 64 records;
- per-record classification `0x0804092C bl 0x08043280` - returns 1 iff the lead byte is SJIS
  (`0x81`-`0x9F` or `0xE0`-`0xEF`);
- half-width path `0x08040ABC`: `strh` the single byte, `sb += 1`, x += width/2;
- wide path `0x08040A8E`: two `ldrb` combined as `(lead<<8)|trail`, `strh`, `sb += 2`, x += width.

**The token dispatch** (`0x080409B4`, the only `cmp r0,#0x87` in the ROM's code): the second byte
`0x40`-`0x45` selects ①..⑤. Each handler saves `sb+2` at `[sp,#0x5C]`, repoints `[sp,#0x58]` at the
frame slot the expansion string was staged into (① `sp+0x00`, ② `sp+0x0C`, ③ `0x14`, ④ `0x1C`,
⑤ `0x24` - the prologue `0x0804081E`-`0x08040852` stages text into those slots (`bl 0x0807B06C`
into `sp+0x00`, a 12-byte fill/copy at `sp+0x0C`; the f4950 record dumps prove `②`'s slot holds the
pool string verbatim), zeroes `sb`, sets the in-expansion flag `[sp,#0x64]=1`,
and then the two families diverge:

| token | branch | target |
| --- | --- | --- |
| ③ ④ ⑤ | `0x08040A4C` `b #0x40b28` | the loop head - the first expansion glyph is classified like any other |
| ① | `0x080409D4` `b #0x40a8e` | the **wide writer** - consumes two expansion bytes into one record, unclassified |
| ② | `0x080409EE` `b #0x40a8e` | same |

So the *first* record of every ①/② expansion is forced CJK-shaped. A CJK expansion is right by
accident (`くん` = `0x82AD 0x82F3`, コナミ = `0x8352 0x8369 0x837E` - the forced pair is the real
pair); a half-width expansion is not: `" kun"` -> `0x206B` (" k", 12-px advance, no glyph) + `u` + `n`,
and an ASCII name does the same (`Konami` -> `0x4B6F` "Ko" + `nami`; pass 34's "ABC" rendered as
`0x4142` + `C`, so its ① was never clean either). The forced path also skips the wrap/advance
accounting at `0x08040936`-`0x08040976`, and the 6-px shift is what leaves the stray `w` at the end
of the third bubble line at f4720.

**The patch** (two 2-byte branch retargets - ① and ② do what ③④⑤ already ship):

| file | old | new | effect |
|---|---|---|---|
| `0x409D4` | `5be0` `b #0x40a8e` | `a8e0` `b #0x40b28` | ① expansion: classify the first glyph |
| `0x409EE` | `4ee0` `b #0x40a8e` | `9be0` `b #0x40b28` | ② expansion: same |

`shortcut:` an empty ①/② expansion now ends the line instead of emitting one garbage record - the
behaviour ③④⑤ already ship, and no name or honorific this game produces is empty.

**Side-effect scan.**
- The ①..⑤ dispatch exists once: `cmp r0,#0x87` occurs at `0x0409B8` only (every other hit of that
  byte pair is tile/palette data in `0x9F`-`0xEA`).
- The routine has exactly one direct call site: `0x0804324C` inside the printer dispatcher
  `0x08043234` (object kind 1/3 -> `0x08040744`, the other kind -> `0x08040DF0`). The dispatcher has
  six call sites, two dialogue-object handler families: `0x3B756`, `0x3B766` and `0x3FE60`, `0x3FE72`,
  `0x3FEE8`, `0x3FF24`. No pointer literal names the routine, so nothing else reaches it.
- The sibling layout routines (`0x0804071C`, `0x08040DF0`, `0x080432A4`, `0x08043380`) contain no
  `0x87` dispatch: they never expand ①..⑤, so they cannot change.
- Only strings that carry the tokens can differ: 32 of the 213 extracted text TSVs, 521 `①` + 109 `②`
  occurrences (story/inline streams + the in-match dialogue blocks). The name-confirm dialog reaches
  the pool text through the `%s%s` format at `0x0803681C` (already-concatenated strings), never as a
  token - confirmed by its 0-px battery rows.

**Proof.** `tools/mgba_run.py` cold `campaign_story.txt`, layout buffer read record by record
(`work/honorific/layrec.py`; EN `" kun"` case, ① = コナミ):

| run (frame f4950 unless noted) | the `①②` records |
|---|---|
| EN before | `8352 8369 837E` **`206B`** `0075 006E` (`+12,+12,+6`) - `play コナミΞun.` |
| EN after | `8352 8369 837E` `0020 006B 0075 006E` (all `+6`) - `play コナミ kun.` |
| EN, ① poked to `Konami` (`0x0201B750`/`0x02021154`/`0x0202A9C0`) | before **`4B6F`** `006E 0061 006D 0069` **`206B`** -> after `004B 006F 006E 0061 006D 0069 0020 006B 0075 006E` |
| EN with the pool rows reverted to くん/さん (`work/honorific/jppool.py`, scratch) | `8352 8369 837E 82AD 82F1` identical before/after (`0x200`-byte window byte-equal, 0 px) |
| JP base ROM + the stage (`work/honorific/jp_after.gba`) | layout window byte-identical at f4835/f4950/f5000/f5100/f5200/f5300, and on the poked `0x702EF0` line (f5250); 0 px at f4720/f4950 |

Battery (`tools/patchdiff.py --patch e04=@patches/code_honorific.tsv`, cold A/B of the two bytes):
campaign_story f4720 `106 px` bbox `(126,130)-(192,154)` (bubble line 2-3: `both Mitani-kun and
コナミ kun` clean, the stray `w` gone), confirm_dialog f950 `0 px`, f1010 `0 px`, survival_game f5450
`0 px`, f6250 `0 px`, rankrec f2450 `0 px`, freeplay f2200 `0 px`, menu f2100 `0 px`. Shipped image
`ab25831c…` (`build.py`, 16 stages) reads the per-byte records at f4950; `tools/smoke.py --smoke` ok.
Artifacts in `work/honorific/`. Full decode: pass 36.

## e05 (pass 47) - `patches/code_kbddefault.tsv`: name entry boots on the A-Z panel
**Symptom** (playtest bug 3): the new-game name-entry screen opens on the hiragana grid, so
the A key inserts kana from the first frame; reaching the alphanumeric panel needs a cursor
walk and even then the engine keeps inserting kana (its own desync, see below).
**Two defaults, one pair of bytes.** What a grid A press inserts: the grid-press composer
`0x08036F7E` reads the scene block u16 `+0x22` (EWRAM `0x0202A9A8`) as the char-table
selector - `0x086880B4` kana / `0x08688178` katakana / `0x0868823C` alnum, two SJIS codes
packed per cell. What the screen paints: the name-entry art object (object table
`0x086FB610`, spawned by the screen init's `bl 0x39954`) starts `F5060000 F5080000
F5090000 F5060000` and falls into the F9 switch at `0x086FB6E4` (`F9 0005 03`: setup field
5 @ `0x0202C2C6`, setter/getter `0x0803C054`/`0x0803C068`, three per-panel bodies
`0x08086FB6F8/718/738` whose subscripts `0x086FB480/4A8/4D0` spawn the mode-pill pair
objects, dark for the selected panel). The name-entry init zeroes both: `0x080366A4`
`movs r2,#0` feeds the stores at `+0x1e/+0x1f` (cursor col/row) and `+0x22` (table), and
`0x080366EC` `movs r1,#0; bl set(field 5)`. The scene wipes the setup fields AFTER the
init, so the field-5 default cannot live in the init - it rides the art object's own
stream, which runs post-wipe: its 4th op is a duplicate `set(6,0)`, spent on `set(5,2)`.
**The patch.** `0x080366A4 movs r2,#0 -> #2`; the two cursor stores keep 0 (`strb r2 -> strb r1`);
`0x080366B6 strh r1,[r4,#0x22] -> strh r2` = alphanumeric table; `0x086FB6AC F5060000 ->
F5050002` = the art object sets field 5 = 2 before its F9, so the alphanumeric body paints
and its pill is dark. Engine behavior kept: the A-press pill handlers (`0x08036EAC/EB8/EC4`,
reachable only with the cursor zone `+0x20` armed) still write field 5 + `+0x22`; the
d-pad pill-row walk keeps its label repaint; SELECT is a dead input on this screen (a
10-frame press changes nothing on the base ROM either, dumps `work/kbddefault/*_sc2_*.bin`).
The base ROM's own quirk - a pill-row walk repaints the panel glyphs while the typing table
stays kana (JP shows katakana art and inserts kana; dumps at `0x0202C2C6`/`0x0202A9CA`) - is
unchanged; the patch boots art and typing consistent on alphanumeric and they never desync.
**Proof.** Cold `tools/routes/name_entry.txt` on the shipped image: f1015 reads the A-Z grid
with the alphanumeric pill dark; `work/kbddefault/route_confirm2.txt` types two grid cells
(f1084/f1100), the name box reads `CC` and RAM `0x0202A9AE` holds full-width `0x8267/0x826C`,
and the confirm chain (START hold, A at f1252) opens `Name: CCΞ-kun. Is that OK?` at f1400;
`name_entry_female.txt` f1060 shows the same A-Z grid in the girl state. Artifacts
`work/kbddefault/` (scratch ROMs, dumps, shots). Battery: the name_entry/confirm_dialog
rows change bbox (the f1015 panel flips kana -> A-Z) and need re-baselining.

## `patches/code_storypaging.tsv` - e06: the story bubble turns a page instead of dropping the tail (pass 49)
**Symptom** (`work/trunc/findings.txt`): every EN say record over 64 glyph records loses its tail - the
user's line stops at "your" (slot `0x703BF4`, 73 records, `self too.` gone); 306 inline rows, 2,400
records never drawn.
**Where the cap lives.** Not in the text: the layout routine `0x08040744`-`0x08040BA0` stops at record 64
(`cmp r0,#0x3f` at `0x08040B36`) and its epilogue `0x08040B3C` returns without the source pointer at
`[sp,#0x54]` (byte offset `[sp,#0x5C]`). The bubble's A press (`0x0804050E`) only sets `object+0x144`
bit 1, which the story stream consumes at `0x080431c4/0x08043218` to advance.
**The patch.** Hook the epilogue: store `{object, resume pointer}` into EWRAM scratch `0x0203C000`
(resume = `sp+0x54 + sp+0x5c` when the loop hit the cap, else 0 - a ①② name token cut by the cap resumes
whole), then hook the A-press branch: with a page pending for that object, call the layout on the resume
pointer and set `object+0 = 3` (typing) instead of signalling the stream. The engine's existing tip arrow
marks the waiting bubble, so the more-affordance needs no art. Cave `0x080FFF00` (144 B, the ROM's last
4 KB of zeros past the EN text tail); two 5-instruction hook thunks (`ldr r3,=CAVE; bx r3` - `b` cannot
reach 16 MB).
**Gotchas.** Far calls inside the cave must be local `bl` veneers + `bx r3`: Thumb `blx r3` takes the
undefined-instruction exception on this core (pc 0x8, lr into the cave) and wedges the game in the BIOS
handler. The re-arm must *not* call `0x0804071c(obj,1)` (that sets `object+0x148` bit 3 and routes the
state machine to state 4, where nothing draws) - restore `object+0 = 3` like a fresh bubble. The A-press
hook must check the pending object id: the story stream re-dispatches the printer at its stalls, so the
poked-cursor diagnostic path fails the test and advances (see pass 49 residuals).
**Battery** (cold A/B of the three windows, `tools/patchdiff.py work/paging/noe06.gba
--patch e06=@patches/code_storypaging.tsv`): confirm_dialog f950/f1010 0 px, survival_game f5450/f6250
0 px, freeplay f2200 0 px, menu f2100 0 px, rankrec f2450 0 px, campaign_story f4720 0 px; campaign_story
f5250/f6000 and campaign_tutorial f17800/f20300/f25140 change because those routes' A presses now spend
on pages - expected, the whole-string semantics are unchanged and the press count becomes
ceil(records/64). Proof shots `work/paging/gates/m_cold_rline.png`, `m_cold_room.png`.

## pass 83 (shipped as a slots-only copy call, no engine stage): the name plates read a 10-row
## plate-spec table — a name past **10 characters** indexes past it and the plate draws nothing.
**Symptom.** In-match HUD top plate (human) blank in EN at f5000/f6200 (and the options panel, result
panel: same composer); bottom plate (CPU) draws `HIKARU`. JP draws both (進藤ヒカル / コナミ).
Pass 32's "no proven screen draws those names" ground for leaving hop 1 of the `e02`/`e03` chain
unpatched is **falsified** by `work/qa/shots/freeplay_menu_pair.png` + `freeplay_game_pair.png`.
**Not a chain hop.** The name reaches the plate: at f2672 (HUD compose) `dmawp` catches the layout call
with `r7 = 0x02020948` (the 12-byte name mirror), `r5 = 10` (byte length of 進藤ヒカル); a read
watchpoint on `0x020200F0` (struct 0x020200A0+0x50, the post-pass-32 human slot) never fires per frame —
the composer lays the string out once into the plate object (`0x0202FFB4`-family slots, 248 B each,
wiped by `0x0804303A`/`0x0800A4CC`). EN and JP reach the same code with the same field pointers.
**The shared hop is the plate-spec table `0x086C2F00`.** Rows are 16 B = 8 u16
`[x][y][cells][1][px][px][tile][0]`, ten rows used: `row = 2*(cells-1)+plate`
(plate 0 = top/human, 1 = bottom/CPU), `cells = ceil(bytes/2)`:
JP rows 0..4 top x = 188,179,174,172,168 at y=69; rows 5..9 bottom, same x at y=149.
Proof (scratch `work/gfx/p82/hudname/probex/`, one in-place row `0x086C2F50 x 174 -> 150`): the CPU
name's ink moved 174..216 -> 150..192, bbox `(150,149)-(204,159)`, nothing else on f6200 changed; the JP
top row pointer `0x086C2F80` (= row 8, 5 cells) was live in r7 at pc `0x0800A4D4`, lr `0x08040BB3`.
Byte-length sweep on EN (poke `0x0202A9A8` = name length at f800): 4/6/10 B draw at ink 173/174/168
(rows 3/5/9) ✓ formula; 12 B and 14 B draw **nothing** — they need rows 10..13, which hold the
neighbouring block (`0,0,0,0,2588,0,2589,0` / `2431,0,0,0,0,0,0,0,2590,...` at `0x086C2FA0+`) →
`cells = 0` → zero glyphs, silently. field[4] is unused (`0x086C2F54+2` 10 -> 6: 0 px diff).
**Field fit.** The plate bar is BG art, identical JP/EN, x=168..220 (53 px, 5 cols × 11 px) — it is
*not* drawn from the spec row (the x=150 probe drew the name outside a bar that did not move), and the
table's widest row is cells 5 = 50 px, so the field caps at **10 Latin glyphs** (5 px each; JP
進藤ヒカル = 5 glyphs = 50-53 px ink). Shipped copy `Hikaru Shindou` = 14 glyphs → 4 over. Short forms
that fit: `Hikaru` (6), `Shindou` (7), `Hikaru S.` (9), `H. Shindou` (10). `text/EN/slots.tsv` not
touched — copy call for the user. Widening right is blocked: the score circle sits at x≈224-240.
**Stage shapes for the coordinator (neither verified, hence no `patches/code_*.tsv`):**
(a) extend the table: `0x086C2F00` is referenced as a literal by 7 config records — `0x086C2390`,
`0x086C23D4`, `0x086C2424`, `0x086D0BC4`, `0x086D0C14`, `0x086F664C`, `0x086F69A8`; repointing all 7 to
a byte-identical copy + 4 new rows (cells 6,7 × 2 plates, 64 B) in a cave is the one-place fix for every
plate the composer draws, and needs no code edit — untested: an equality compare against `0x086C2F00`
somewhere would break it, and the new rows' art is capped by the 53-px bar anyway.
(b) clamp `cells` to 5 at the index site — site not pinned: the row pointer is formed in the function
whose `bl 0x0800A4CC` is at `0x08040BB0` (prologue ≈`0x08040B96`); the per-glyph run splitter below it
(`0x08040DF0`-`0x08040F60`, run cap `cmp r1,#0x2f` at `0x08040EC2`, entry array indexed `r8+4+4*count`)
is *not* the index site. ROM read watchpoints never fire on `0x086C2F50`-family addresses (mgba traps
RAM only), so pin it by disassembling `0x08040B96`-`0x08040DF0`.
**Battery for a future stage**: `tools/routes/freeplay_game.txt` f5000/f6200, `freeplay_options.txt`
f7900, `freeplay_resign.txt` (EN drifts off the result panel by f7800 — find the shared panel frame),
diffed vs JP and vs the previous EN frame; probes and shots kept in `work/gfx/p82/hudname/`.
**Resolution (pass 83, shipped, no code).** The cap is the engine's, JP included (its own name-entry
save clip is 13 B, so a 7-kana JP name blanks the same way) - widening the plate is not needed to make
English read. `text/EN/slots.tsv` table-6873E4 rows are now measured against the cap: `Hikaru` (6),
`Yoshitaka` (9), `Kosuke` (6), `Akira` (5) take ladder rung 2 (TRANSLATION-RULES 1); `Yuta Fukui`,
`Asami Nase`, `Tatsuhiko`, `Sumikoro` already fitted. Proof pairs `work/gfx/p83/hudname/`: f5000/f6200
HUD top plate blank -> `Hikaru` beside JP 進藤ヒカル; f7500 card row `HIkaru` (clipped mid-glyph) ->
`Hikaru`. Shapes (a)/(b) above stay the route if a longer rendering is ever wanted; the 53-px BG bar
caps either one at 10 glyphs. Shots for the probe itself are in `work/gfx/p82/hudname/` (the probe ran
under the pill's pass number).

## `patches/code_kanaoff.tsv` - e08: the name-entry kana pills go away for good - two-layer engine lock + capsule removal (pass 100)
**Symptom** (user playtest 2026-12-05, complaint 1): the HIRAGANA/KATAKANA mode pills are still
selectable and the leftover empty capsules are still drawn. Rulings 13 + 23 had killed kana
*input* and pass 50/68 blanked the pill *labels*, but the capsules themselves are still painted
and the A-press handlers still select them - ruling 23's "not drawn / cannot switch" was half-done.
**Two exploit vectors** (both ramwp-measured on the JP base under `tools/routes/name_entry_mash.txt`,
1706 frames mashing A/SELECT/d-pad; full engine map in `docs/re/name-entry.md`):
1. the row-5 walk quantizes cols 7-14 onto the three pills, so the cursor stops on - and highlights -
   the kana capsules, and A there flips the char table (zone-1 handler -> hiragana, zone-2 -> katakana);
2. SELECT cycles the table 2->0->1->2 wherever the cursor is (`0x08036DEC-0x36E72`), no pill row involved.
**The lock** - 9 in-place rows, per-site rationale in the TSV header:
- **Layer B** (5 halfwords): row-5 walk stops become cols 0-6 and 14 only (right from 6 jumps to 14,
  the A-Z pill; left from 14 to 6; left from 6 steps to 5), so cols 7-13 are never a stop and the
  zone-1/zone-2 A handlers become unreachable (left as dead code, not patched); the SELECT gate
  `0x08036DE0` is nopped (`movs r0,#4` -> `#0`), killing the cycle block.
- **Layer A** (4 words, data-only backstop, game-1's two-layer playbook): composer pools 0/1 ->
  alnum table `0x0868823C`; F9 jump slots 0/1 -> alnum body `0x086FB738`. A stray non-alnum mode
  value (debug poke, future path) then still types latin AND paints the alnum panel.
**Art removal**: `tools/gfx_nameblob.py` carries `REMOVE = [(116, 112, 226, 126, 5)]` (x1/y1
exclusive; fill = panel grey 5) applied after the SPEC label-blank loop; the regenerated
`patches/gfx_nameentry_pills.tsv` moves 1319 bytes - the full three-capsule band x116-225,
y112-125 -> value 5 (pass 103 widened x1 188 -> 226; pass 109 pulled y1 128 -> 126, the capsule
row's true bottom - the OK button's top outline starts at y126, so the old y1=128 clipped the
un-selected OK pill). ZERO overreach: 0 bytes at x<116, x>=226 or outside y112-125. All three
capsules (HIRA x116-151, KATA x152-187, A-Z x188-225) blank to panel grey 5 and draw nothing.
**Proof**: ramwp watchpoints `--range 0x0202A9CA:2:2` + `--addr 0x0202C2C6` on the mash route - each
mode word written EXACTLY ONCE, f=1580, old=2 new=2 (a no-op); the selector cannot leave alnum.
ROM-wide u32 pointer scan after the patch: hiragana 0 refs, katakana 0 refs, alnum 3 (pinned by
`tests/test_code_kanaoff.py::test_no_kana_table_references_survive`). Non-tautology: the pre-pass-100
stage writes grey 5 zero times, so the updated `test_gfx_namepill3.py` assertion fails against it
(`work/gfx/p100/oldcontract.py`).
