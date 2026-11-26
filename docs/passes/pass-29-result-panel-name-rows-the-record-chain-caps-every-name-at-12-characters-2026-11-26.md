## Pass 29 - result panel name rows the record chain caps every name at 12 characters (2026-11-26)

### Scope
`work/g2recon/res_check/...f007800.png`: the cold resign-result panel prints
`Shindou Hika` immediately followed by `コナコナミ` on one line. Decode the two name
rows end to end; fix the engine rather than shorten the names (standing ruling).
Repro: `tools/mgba_run.py "build/Hikaru no Go 2 (English).gba" --route tools/routes/freeplay_resign.txt
--poke 800:0x0202A9A8:6 --frames 7801 --shot 7800` (5 s). Everything below is from
`work/g2recon/rp/` (per-frame WRAM dumps, `--ramdump`, `tools/ramwp.py`, disasm of the JP base).

### The panel row decoded (new)
The result screen block is `0x02020780` (pointer literal at `0x08016BAC`; handler `0x08016BC8`,
composer `0x08016D48`, `r7` = the block, ~0xB0 bytes, all composed lines live in it):

| field | offset | JP | EN |
| --- | --- | --- | --- |
| mode name | `+0x08` (16 B) | `フリー対局` | `FREE GAME` |
| **winner name** | **`+0x18` (16 B)** | `進藤ヒカル\0` (11 B, fits) | 16 B then runs into the next field |
| **loser name** | **`+0x28` (16 B)** | `コナミ\0` (7 B, fits) | `コナミ\0` |
| stone rows / dash | `+0x38`, `+0x48` | kept JP | kept JP |
| score / result word | `+0x58`, `+0x68` | - | `Move 1`, `B ` |

So **the panel physically holds a 14-char name** (14 + NUL = 15 <= 16). The overlap is not a
cell-count problem: the winner's string is *not terminated inside its own field*, so the
printer (`%14s` = minimum width, no maximum, at `0x08017114`) keeps going across the field
boundary and draws the loser's field with it. `Shindou Hika` + `コナ` = the 16 bytes of the
winner field, `コナミ` = the loser field.

### Where the name is cut: three chained records, 13 then 12 bytes
1. **Freeplay opponent list** `0x0201B708`, stride `0x14`: `[u32 points][name 13][b b b]`
   = `Shindou Hikar` + `01 01 00` - the 14th character is overwritten by a flag byte, exactly
   pass 17's bug class (different array, stride 20 with no slack: 4+13+3).
2. **Match block** base literal `0x02020884`, names at `+0xC4` (winner) and `+0xD0` (loser) -
   12 bytes each; writer: strcpy at `0x0801812A` (dst `+0xC4`) and `0x08018158` (dst `+0xD0`);
   consumers: `0x08017AA6`/`0x08017AB0` and the record-setter call `0x0800E990`/`0x0800E9A8`
   (`recSetNames` = `0x08029044`, sources `r4+0x50` / `r4+0x5C` of the in-match block).
   Second strcpy lands on the first one's tail -> 12 characters survive.
3. **Match record** `R = 0x020280D4` (0xDC bytes, copied whole by `0x080292EC`/`0x08029304`,
   only ever referenced inside the module `0x08028F00`-`0x08029800` - the layout is fully
   encapsulated): name fields `+0x24` / `+0x30`, setter `0x08029044`, getter `0x0802906C`
   (callers `0x08016EAC`, `0x08016F00` = the result panel, `0x029C74` = the record screens).
   Again 12+12, so the record holds `Shindou Hika` + `コナミ` with the NUL sitting in the
   loser's field, and the panel's strcpy inherits the bleed.

JP never shows this: every JP name is <= 11 bytes, so each 12/13-byte field self-terminates.

### Verified patch (not shipped - see Decision)
`patches/code_resname.tsv` (drift-asserted against the current EN build; 4 Thumb `adds`
immediates in the record module, same shape as `patches/code_rankname.tsv`):

    168014 2430 a030   # 0x2904e  SET name1: adds r0,#0x24 -> #0xA0
    168022 3034 b034   # 0x29056  SET name2: adds r4,#0x30 -> #0xB0
    168052 2431 a031   # 0x29074  GET name1: adds r1,#0x24 -> #0xA0
    168058 3034 b034   # 0x2907a  GET name2: adds r4,#0x30 -> #0xB0

`R+0xA0`..`R+0xBF` (0x02028174-0x02028193) is untouched: zero in all 31 EN frame dumps and
in the JP f7800 dump, no pool literal or indexed access to those offsets anywhere in the
module, and the whole-record copies (0xDC) carry the new slots for free.
Proof it takes effect: `work/g2recon/rp/scratch_wram7800.bin` (patched scratch ROM) has
`name1`/`name2` at 0x02028174 / 0x02028184 and the panel copies from there. It does **not**
change the screenshot - the string handed to the setter is already cut to 12 characters
upstream (hop 2), so this stage alone is a prerequisite, not a fix. Not wired into
`build.py`; nothing shipped, so no regression surface (rankrec f2450 / in-match f6200
untouched - no build change was made).

### What a complete fix needs (the decision this pass hands to Main)
Widen the two remaining hops. (3) is done above. (2) has no room in its block: `+0xC4..+0xDB`
is 24 bytes and two 15-byte names need 30; the byte at `+0xDC` and the params at `+0xE0`
are live (`0x08017AEA`, `0x08018124`), and the region from 0x02020978 is inside the 0xE4-halfword
save copy at `0x08019002` (so a new scratch area there changes the save block's content).
(1) has stride 0x14 with no slack, so its repack must keep the stride (name field + the
3 flag bytes + the points u32 = exactly 20). Options, cheapest first:
- **A**: give hop 2 a name pair of its own in fresh EWRAM outside the saved block (2-3 patch
  sites: `0x0801812A`, `0x08018158`, `0x08017AB0`), plus stage (3) - full 14 characters.
- **B**: repack the freeplay list in place (pass-17 style, stride preserved) *and* relocate
  hop 2's loser name - also fixes the list screens' `Shindou Hikar`.
- **C**: revert to game 1's sanctioned short forms (`Shindou H`) - zero engine risk, drops
  the full-name ruling.

### Gotcha (also in docs/skill-gotchas.md)
mGBA's Python watchpoints do **not** fire for the engine's bulk copiers - `0x0800A490` (word
`ldm/stm` memcpy), `0x0800A478` (halfword), `0x08007B06C` (word-wise strcpy, one `svc`-free
ARM loop). A record that visibly changes between frames yields zero write hits, which reads
like DMA; there is no EWRAM<-EWRAM DMA in this game (the only `svc #8` is at `0x08079290`).
Find the copiers by scanning `bl` targets instead (34 strcpy sites, 76 memcpy sites).
