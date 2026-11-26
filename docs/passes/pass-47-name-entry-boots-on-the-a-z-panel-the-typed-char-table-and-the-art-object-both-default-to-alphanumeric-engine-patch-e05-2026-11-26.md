## Pass 47 - name entry boots on the A-Z panel: the typed-char table and the art object both default to alphanumeric (engine patch e05) (2026-11-26)

### Scope
Engine patch `patches/code_kbddefault.tsv` (e05 in `docs/re/engine-patches.md`), playtest bug 3:
the new-game D-pad keyboard defaulted to hiragana - art and typing - on the English screen.
The ask: the A-Z grid on frame one, latin characters under the cursor, pills still work.

### What the engine actually does
Two independent defaults, both zeroed by the name-entry init:
- the grid-press composer `0x08036F7E` picks the char table from the scene block u16
  `0x0202A9A8+0x22` (kana `0x086880B4` / katakana `0x08688178` / alnum `0x0868823C`,
  two SJIS codes per cell) - the init block `0x080366A4-0x080366B6` stores 0 into
  `+0x1e/+0x1f` (cursor) and `+0x22`;
- the art object (`0x086FB610` table, spawned by the screen init `bl 0x39954`) opens with
  four `set` ops and falls into an F9 switch (`0x086FB6E4`) on setup field 5 (`0x0202C2C6`,
  u16 slots at `0x0202C2B8+4+2i`), three bodies (`0x08086FB6F8/718/738`) spawning the
  per-panel pill/glyph objects (subscripts `0x086FB480/4A8/4D0`).
The scene wipes the setup fields after the init (`0x080366EC`'s `set(5,0)` included), so
the field-5 default has to ride the art object's own stream, which runs post-wipe.
Measured engine quirks kept as-is: the pill A-press handlers (`0x08036EAC/EB8/EC4`) only
fire with the cursor zone `+0x20` armed (no d-pad walk in any probed route arms it); a
pill-row walk repaints the panel glyphs WITHOUT touching field 5 or `+0x22` (JP shows
katakana art while still inserting kana - base-ROM dumps `work/kbddefault/*_p*.bin`);
SELECT changes nothing on this screen on the base ROM (10-frame press, dumps `*_sc2_*.bin`).

### The change
Five drift-asserted rows, one init instruction window plus one art-script op:
`movs r2,#2` (`0x080366A4`), the cursor stores keep their 0 via r1 (`strb r2 -> strb r1`,
`0x080366B2/0x080366B4`), `strh r1 -> r2,[r4,#0x22]` (`0x080366B6`) = alnum typing table,
and the art object's duplicate 4th op `F5060000 -> F5050002` (`0x086FB6AC`) = `set(field 5,2)`
before its F9 = alnum pill dark + alnum panel painted. Boot art and typing are consistent;
they cannot desync because nothing else moves either variable on any reachable input.

### Proof (shipped image, `build.py` 18 stages, sha1 `5ad1233e…`)
- `tools/routes/name_entry.txt` f1015: A-Z grid, alphanumeric pill dark (READ).
- `work/kbddefault/route_confirm2.txt`: two grid cells typed (f1084/f1100), name box `CC`,
  RAM name at `0x0202A9AE` = full-width `0x8267/0x826C`; START hold + A opens the confirm
  dialog reading `Name: CCΞ-kun. Is that OK?` at f1400 (latin flows through the ① expansion).
- `tools/routes/name_entry_female.txt` f1060: same A-Z grid in the girl state.
- JP-parity state dumps before/after the same walks (`work/kbddefault/`): field 5, `+0x22`
  and the zone word behave exactly as on the base ROM.

### Battery
The `name_entry` (and confirm-dialog) DIFF rows change bbox: the f1015 panel flips kana ->
A-Z. Needs re-baselining by the coordinator. Gate: `tools/check.py` green (175 passed).
