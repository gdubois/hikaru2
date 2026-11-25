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
