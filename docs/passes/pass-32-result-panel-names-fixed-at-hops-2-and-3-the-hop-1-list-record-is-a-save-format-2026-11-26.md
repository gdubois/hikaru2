## Pass 32 - result-panel names fixed at hops 2 and 3; the hop-1 list record is a save format (2026-11-26)

### Scope
Pass 29 handed the coordinator a three-hop decode and a decision. The ruling was: fix the engine,
do not shorten the names. This pass ships the hop-2 + hop-3 half (`patches/code_namechain.tsv`,
14 rows) and closes hop 1 as *not patchable in place* with the evidence below.
Repro (unchanged from pass 29, scratch ROM `work/namechain/scratch.gba` = the whole `build.py`
chain written outside `build/` by `work/namechain/scratch_build.py`):

    python3 -X utf8 tools/mgba_run.py work/namechain/scratch.gba --route tools/routes/freeplay_resign.txt \
      --poke 800:0x0202A9A8:6 --frames 7801 --shot 7800 --shot-out work/namechain \
      --ramdump 7800:wram=work/namechain/ew_f7800.bin

### Hop 2 is the match struct `0x020200A0`, not the `0x02020884` snapshot
Pass 29/e02 named hop 2 as the block at `0x02020884` with names at `+0xC4`/`+0xD0` (12 B each). That
pair still exists and still clips (`+0xC4` = `Shindou Hika` at f7800), but nothing draws from it: the
pair the setter writes and the composer prints lives in the match struct at `0x020200A0`, whose only
pointer literals sit inside one module (`0x0800CC9C`-`0x0800EC18`). Census of every `add rN,#imm` in
that module (`(h & 0xF800) == 0x3000`, 28 distinct immediates) gives the field map:
`+0x0C/+0x0D/+0x10/+0x13/+0x14`, `+0x28/+0x29/+0x2A/+0x2C` (live flag bytes), `+0x33/+0x36/+0x37`,
`+0x50` (8 sites) and `+0x5C` (7 sites) - the name pair - then `+0x68`, `+0x84`, `+0x8C`, `+0x90`,
`+0xB8`..`+0xE0`. Nothing computes an offset inside `+0x30..+0x4F`, and that 32-byte gap is zero in
every EWRAM dump taken in this repo (34 match frames plus the rankrec and boot-idle dumps). So:

- **name1 stays at `+0x50`** and gains room to `+0x5E` - 15 bytes, enough for `Shindou Hikaru` + NUL.
- **name2 moves from `+0x5C` to `+0x40`.** The three computes that reach `+0x5C` *by chained add*
  follow: `0x0CE2C` (`+0x5C`+`0x0C` -> `+0x68`, the sub-record pointer) becomes `#0x28`; `0x0CE4C`
  (`+0x5C`+`0x84` -> `+0xE0`) becomes `#0xA0`; `0x0CE88` (`+0x29`+`0x33` -> `+0x5C`, the label slot)
  becomes `#0x17`. Keeping name1 in place leaves its own chained computes (`+0x50`+`0x90` -> `+0xE0`
  at `0x0CE28`, `+0x50`+`0x8C` -> `+0xDC` at `0x0xCE48`) untouched - that is why only one half of the
  pair moved, and it is 6 rows shorter than moving both.
- Direct `adds #0x5C` sites retargeted: writers `0xE94E`, `0xE95A`; setter sources `0xE98A`, `0xE9A6`;
  composer label slots `0xCE18`, `0xCE3E`, `0x0CED2`. After the stage no `adds #0x5C` is left in the
  module. The four composer sites hand the pair to the HG05 label table at `sp+0x64`/`sp+0x68`.

### Hop 3 is pass 29's four immediates
`0x2904E 24->A0`, `0x29056 30->B0`, `0x29074 24->A0`, `0x2907A 30->B0` - the record
(`0x020280D4`, 0xDC bytes) name pair moves from `+0x24`/`+0x30` to the dead `+0xA0`/`+0xB0`. Scan
after the patch: no `adds` with `#0x24`/`#0x30` remains in the record module
(`0x08028F00`-`0x08029800`), `#0xA0`/`#0xB0` appear at exactly those four sites, and the record
pointer literal appears only inside the module (37 sites, `0x28FA8`-`0x29784`) - the layout is
encapsulated, and the whole-record copies (`0xDC` at `0x292EC`/`0x29304`) are layout-free.

### Proof (all read, `work/namechain/`)
f7800 on the scratch: `Shindou Hikaru` whole on the winner row, `コナミ` whole on the loser row, no
collision, the `●――`/`○――` dashes and `SCORE -1080` intact. RAM: struct `+0x50` = `Shindou Hikaru`,
`+0x40` = `コナミ`, gap `+0x30..+0x3F` still zero; record `+0xA0`/`+0xB0` hold the same pair; panel
block `0x02020780+0x18`/`+0x28` hold the same pair. Battery rows (JP-vs-EN px, `qa_tour` frames):
rankrec f2450 `5249 -> 5249`, freeplay f2200 `3178 -> 3178` (both shots byte-identical to the
recorded EN shots), freeplay_resign f7800 `2113 -> 1936`, and freeplay_game f6200 `394 -> 341` -
the extra change is a *fix*: the 53 px at x127-134,y0-7 (the in-match plate's junk glyph after the
clipped name, same class as pass 17's star glyph) are gone and that box is now byte-equal to JP.

### Save cycle
The saved data is id-based, not name-based: the match record's names appear nowhere in SRAM after a
survival-ladder save (`work/namechain/surv_en.sav`, SRAM dumped at f11500), and the only name strings
in SRAM are the 13-byte rating-list records (see hop 1). The block copies that do exist are verbatim
- `0x08019002` copies `0xE4` halfwords between two pointer slots of the block, the record travels as
whole 0xDC copies - so moving fields inside a block cannot misplace save data, and the hop-2/hop-3
writers re-run at the start of every match. Verified end to end: booting with the survival save
loaded (`--sav work/namechain/cycB.sav`) and replaying `freeplay_resign.txt` gives the same f7800
shot (250 px vs the recorded EN shot, identical to the fresh-boot run) with `Shindou Hikaru` at
struct `+0x50`, `コナミ` at `+0x40` and both at record `+0xA0`/`+0xB0`.

### Hop 1 (the freeplay list) - not patched, and why
The `0x0201B708` stride-`0x14` block is the EWRAM image of a **SRAM save block**: at f3169 it is
loaded as one 0x204-byte memcpy (`0x08007A7FC`, called from `0x08003821C`-`0x080038262`) and summed
by the `ldm/checksum` loop at `0x0800114A`-`0x0800115C`; the same 20-byte records sit in SRAM at
`0x2970`+ (`Shindou Hikar` + `01 01 00`). Record = `u32 rating`, `name[13]`, three trailing bytes
(`id` pair + `0x00`) = 4+13+3 = 20 exactly, so there is **no slack**: 14 characters plus a NUL need
two more bytes and there is nowhere to put them without moving the id bytes, which the game writes
per record and carries in the save. A stride repack (`0x14` -> `0x18`) would grow that save block
516 -> 612 bytes and shift every field after it, and existing saves would be read wrong. Against
that: no proven screen prints these names. The character-select screen (f1900) draws portraits and
`RANK n`; the freeplay entry screen (f2200) draws mode buttons; the record screens draw names taken
from the pointer table at `0x086873E4` (which is why pass 17's rankrec rows already print full
names). On those routes the only field-level readers of the 13-byte names are the word-strcpy loop
(`0x08007B06C`, hits at `0x7B0CC`/`0x7B0E2`) and the block's own copy/checksum. Reading the pair
whole (watch on `+0x11`/`+0x12` over `freeplay_resign`, `rankrec`, `mgmt`) yields only the bulk
copier and the checksum loop - the id bytes are not consumed individually anywhere proven. Left as
is; if a future screen needs it, the fix is a save-format change, not a stage.

### Residuals
- `0x02020884+0xC4`/`+0xD0` (12 B) still hold clipped name snapshots; nothing draws from them.
- The SRAM rating-list records still carry 13-byte names (hop 1, above).
- `Sumikoro Shinichiro` (19 chars) is still cut at rankrec's 14-glyph pixel budget - pass 17's
  measurement, a display-form question for `text/`, not an engine cap.

### Gotchas
- An `add rN,#imm` census misses a field accessor reached by a *chained* add: `+0x5C` was also
  computed as `+0x29` then `#0x33` (`0x0CE88`). Retarget one leg and keep the sum.
- `--ramdump FRAME:wram=` (not `ewram`) in `tools/mgba_run.py`; `--dump` takes `REGION=path` without
  a frame, `--ramdump` takes `FRAME:REGION=path`.
