# Name entry (this ROM)

The pre-campaign/pre-freeplay name-entry screen. Engine facts measured with `ramwp` watchpoints,
disassembly (`tools/disasm.py`) and ROM-wide pointer scans (pass 100). Game 1's counterpart is
`../hikaru/docs/re/name-entry.md` - technique only, **every address there is game 1's**; the two
screens are different object setups (game 1: EWRAM keypad object; game 2: art-object pills).

## Scene state block (WRAM)
- Base `0x0202A9A8`: u16 screen phase (zeroed by the scene-init at f776 - the warp-poke target the
  route files use to skip name entry).
- `+0x1E` u8 grid column (0-14) @ `0x0202A9C6`; `+0x1F` u8 row (0-6) @ `0x0202A9C7`.
- `+0x20` u16 cursor zone @ `0x0202A9C8` - arms the pill handlers (zone armer `0x08036D0E-0x36D20`).
- `+0x22` u16 char-table selector @ `0x0202A9CA`: 0 = hiragana, 1 = katakana, 2 = alnum.
- Second mode field `0x0202C2C6` (the F9 art object's setup field 5).
- Init block `0x080366A4-0x366B8` (patch e05, `patches/code_kbddefault.tsv`, pass 47) defaults the
  selector to 2 (alnum) at boot.

## Walk / input handlers (all `0x0803xxxx`, THUMB)
- Walk body `0x08036BD2-0x36D4E`; row-5 (pill row) entry `0x08036BDA`; column bound `0x08036BE2`;
  RIGHT edge `0x08036BEE-0x36C04`; LEFT edge `0x08036C08-0x36C20`.
- Zone writes `0x08036CF6-0x36D24`.
- SELECT block `0x08036DE0-0x36E0C` (gate `0x08036DE0`); the table-cycle block
  `0x08036DEC-0x36E72` cycles the selector 2->0->1->2 wherever the cursor is (`strh table+1`
  @ `0x08036DF0`, wrap @ `0x08036DFA`, zone snap @ `0x08036E10`) - no pill row involved.
- A-dispatch `0x08036E82`; handlers z1 `0x08036EAC` (hiragana; store @ `0x08036EB4`),
  z2 `0x08036EB8` (katakana; store @ `0x08036EC0`), z3 `0x08036EC4` (store @ `0x08036ECE` = 2),
  z4 `0x08036ED2` (name validation).
- Composer `0x08036F7E` reads the selector and branches mode 0 -> `0x08036F96`, 1 -> `0x08036FB8`,
  2 -> `0x08036FE4`; each branch computes `code = col(+0x1E) + row(+0x1F)*15`, `r1 = code*2`,
  then `ldr r2,[pc]` loads ONE table pointer and fetches SJIS via `bl 0x0803A460`. The
  branch->pool map is 1:1: mode 0 -> pool `0x08036FB4`, mode 1 -> pool `0x08036FE0`,
  mode 2 -> pool `0x0803707C`. Set helper `bl 0x0803C054` (`strh r1,[r0]` @ `0x0803C05C`).

## Char tables (ROM)
- 196 bytes apart: hiragana `0x086880B4`, katakana `0x08688178`, alnum `0x0868823C`
  (fullwidth SJIS Latin, `0x8260` = Ａ … `0x8279` = Ｚ).
- Each table is referenced EXACTLY ONCE - the composer literal pools above (ROM-wide
  little-endian u32 scan, pass 100). No pointer array, no other consumer: repointing a pool
  re-points the whole mode.

## Art objects (the pill capsules)
- Object table `0x086FB610`, spawn `bl 0x08039954`.
- F9 switch `0x086FB6E4` (`F9 0005 03`, switch on setup field 5 @ `0x0202C2C6`); jump table
  `0x086FB6E8`: slot 0 -> body `0x086FB6F8` (hira panel), slot 1 -> `0x086FB718` (kata panel),
  slot 2 -> `0x086FB738` (alnum panel); bodies 0x20 apart, each referenced only by its own slot,
  identical except a mode word.
- e05's 4th op `F5050002` @ `0x6FB6AC` = set(5, 2) -> alnum panel + dark alnum pill.
- Capsule geometry (gfx): 3 capsules, x origins 116/152/188, W 36 px, y ~112-127; HIRA tile
  origin x112 (8-px tiles; the capsule body starts at 116); face index 6, panel grey 5
  (RGB 148,148,148).

## The pass-100 lock (ruling 23 completion) - `patches/code_kanaoff.tsv` (e08)
Two exploit vectors, both ramwp-measured on the JP base under `tools/routes/name_entry_mash.txt`
(1706 frames mashing A/SELECT/d-pad):
1. the row-5 walk quantizes cols 7-14 onto the three pills (right from 6 -> 7, right from 7-9 -> 11,
   left from 14 -> 11, ...), so the cursor stops on - and highlights - the kana capsules, and A
   there flips the table (zone-1 handler -> hiragana, zone-2 -> katakana);
2. SELECT cycles the table 2->0->1->2 wherever the cursor is, with no pill row involved.

The lock is 9 in-place rows (per-site rationale in the TSV header):
- **Layer B** (5 halfwords): row-5 walk stops become 0-6 and 14 only - right from 6 jumps to 14
  (the A-Z pill), left from 14 to 6, left from 6 steps to 5, right from 14 wraps to 0. Cols 7-13
  are never a stop, so the zone-1/zone-2 A handlers become unreachable (left as dead code, not
  patched). The SELECT gate `0x08036DE0` is nopped (`movs r0,#4` -> `#0`), killing the cycle block.
- **Layer A** (4 words, data-only backstop, game-1's two-layer playbook): composer pools 0/1 ->
  alnum table `0x0868823C`; F9 jump slots 0/1 -> alnum body `0x086FB738`. A stray non-alnum value
  (debug poke, future code path) then still types latin AND paints the alnum panel.

Post-patch, the only writers of the selector are the init block (e05: 2 at boot) and the zone-3
A handler (`0x08036ECE`: 2) - the mode cannot leave alphanumeric. Kana table references after the
patch: hiragana 0, katakana 0, alnum 3 (u32 scan; pinned by
`tests/test_code_kanaoff.py::test_no_kana_table_references_survive`).

## Proof (pass 100, numeric - no vision)
- ramwp watchpoints `--range 0x0202A9CA:2:2` + `--addr 0x0202C2C6` on the 1706-frame mash route:
  each written EXACTLY ONCE, f=1580, old=2 new=2 (a no-op).
- Graphics: `tools/gfx_nameblob.py` carries `REMOVE = [(116, 112, 226, 126, 5)]` (x1/y1 exclusive;
  fill = panel grey 5) applied after the SPEC label-blank loop. The regenerated stage moves 1319
  bytes across the three-capsule band x116-225, y112-125 (pass 103 widened x1 188 -> 226; pass 109
  pulled y1 128 -> 126 - the capsule row's true bottom, since the OK button's top outline starts at
  y126 and the old y1=128 clipped the un-selected OK pill). ZERO overreach: 0 moved bytes at
  x<116, 0 at x>=226, 0 outside y112-125. All three capsules blank to uniform value 5, all
  attributed to tiles (0 missing), so `test_gfx_nameblob.py`'s band assert is safe.
- Non-tautology: the pre-pass-100 stage (261 rows) writes grey 5 ZERO times, so the updated
  `test_gfx_namepill3.py` assertion fails against it (`work/gfx/p100/oldcontract.py`).

## Tests
- `tests/test_code_kanaoff.py` (5): nine in-place rows; Layer A u32 repoints; Layer B halfwords;
  e05 defaults survive (kbddefault + kanaoff); the pointer scan above.
- `tests/test_gfx_namepill3.py`, `tests/test_gfx_nameblob.py`: updated for the kana-capsule
  removal - kana rows must write grey 5, A-Z rows keep face 6 + label ink, and nothing left of
  x116 moves (pixel-level map).