## Pass 197 (2026-12-19): the cave-2 encoding conversion renders the dialog name as clean half-width Ws at the 6 px pitch on scratch while the pill bars stay with BandDataPatch and the save stays full-width
## What this pass was
The implementation slot for pass 196's top pick (record-encoding conversion inside the existing EN
cave), on Main's mandate of 2026-12-19 12:43 ("implement it now, slot 2, pass 197"). Extend the
cave hooked at `0x08040AA0` (cave at `0x08FFFE38`, stage `patches/code_namepitch.tsv`, remap table
`0x08E2246C`) so that on a table hit it ALSO rewrites the record code16 at `[r6]` to the table's
ASCII value; prove on scratch per surface; keep the pass-177 register contract and save compat.
## What was established
1. **The cave-2 image grew 56 -> 64 bytes and the design-phase image had a broken loop branch.**
   The extension parks the record pointer in r1 at entry (`3146` mov r1,r6 - r1 is dead across the
   8-byte window, reloaded at `0x40AAE`), and on a hit adds `ldrh r2,[r5,#2]` + `strh r2,[r1]`
   before the halving. The design-phase image's loop-back `b` encoded `f1e7`, which targets the
   pool-load `ldr r5,[pc,#0x20]` at `0x08FFFE4E` instead of the loop head `ldrh r6,[r5]` at
   `0x08FFFE50` (the layout shift from inserting mov r1,r6 moves the head one halfword later than
   in cave 1); the mini-emulator test caught it as an infinite scan. Corrected to `f2e7`
   (target `0x50`). The corrected image is what the TSV now carries and what the scratch ran.
2. **Mini-emulator proof (tests/test_name_narrow_pitch.py, 8 tests).** Hit fixture (source pair
   `0x8276` SJIS order at r4, wide record at r6): record code16 rewritten to the table's ASCII
   `0x0057`, pitch 12 -> 6 with the half-width path's exact `(v+sign)>>1` rounding, r4/r6/r7
   preserved, bx back to `0x08040AA9`. Miss fixture (kana `0x82A0`): record and pitch untouched.
   Save-path test: the code16 store at `0x40A9A` precedes the hook and the 13-byte write reads the
   input/confirmed buffer (`mov r1,r9` at `0x38256`; strlen writer `0x07B0A8`), so the rewrite
   cannot leak into the save. Hook bytes decode; the literal pool resolves to the stager return.
3. **On-screen proof, dialog surface (work/p196/scratch197.gba = build ROM + the 64-byte image,
   route tools/routes/name_alnum_confirm.txt).** f1700 wram slice `0x0202FA78`: label records
   `N a m e :  ` codes `0x4E/0x61/0x6D/0x65/0x3A/0x20` stride 6 (unchanged from pass 196), name
   records now `code=0x0057` x=44,50,56,62,68,74 **stride 6** (pass 196 measured `0x8276` stride 6
   pre-fix), trailing `.` at x=80. 4x zoom of the dialog: six legible half-width Ws in the label's
   font class, no bars, no magenta caps - the squashed wide art is gone because the consumer now
   takes the narrow leg on clean 6x12 atlas art.
4. **Pill regression, expected.** f1500/f1700 pill shots still show bars. Per mandate item 3 this
   is correct: the pill's code side is already narrow (`0x0057` stride 7 via the e11 queue hook,
   pass 196 measurement) and its residual bars are the stager-chain band geometry at
   pc `0x08042C0A` - BandDataPatch's lever (work/p195/), explicitly out of this slot's scope.
5. **Save compat proven by round trip.** Committing the name on scratch wrote SRAM `0x2910`:
   `82 76` x6 (full-width W units, SJIS order) + terminator; no `57 00` ASCII leak anywhere in the
   32 KB save. Old saves and JP saves stay readable: the rewrite touches only the layout routine's
   per-frame display scratch (queue `0x0202FA78`), never the confirmed buffer.
6. **Falsifiers ran.** (a) Pre-fix the dialog queue read `0x8276` (wide) while bars - encoding was
   the lever; the pill pre-fix read `0x0057` (narrow) while still bars - geometry, not encoding,
   so the pill stays with BandDataPatch. Post-fix the dialog reads `0x0057` AND renders clean, so
   falsifier (a) does not fire on the dialog. (b) r6 liveness: `strh r1,[r6]` at `0x40A9A` precedes
   the hook entry and the rewrite landed on-screen - r6 is live, falsifier (b) does not fire.
   (c) A saved-name surface bypassing the layout routine: UNREACHABLE on-screen this slot - the
   repo carries no recorded save (work/nameremap/r15.sav misfires "Save data not found" on the
   LOAD list; a name-only save yields an empty LOAD list per the reload_load route header, and
   creating a recorded save is a campaign playthrough outside the slot). It stays [inference]: the
   saved display re-reads the same full-width code units and rides the layout-routine family
   (pass 196 item 6), so it inherits the conversion; the record-byte column is identical JP/EN.
## Evidence table (post-fix)
| surface | renderer (addr) | glyph source | JP/EN byte diff | probe resting on |
|---|---|---|---|---|
| dialog name line | kind 0/3 leg `0x4324C` -> layout `0x40744`; hook `0x40AA0` -> cave `0x08FFFE38` | narrow branch after rewrite: clean 6x12 atlas at 6 px | codes rewritten `0x8276`->`0x0057` in display scratch; save units identical | wram slice `0x2FA78` f1700 (scratch197); 4x zoom shots197/zoom_dialog_f1700.png |
| name pill | kind-1 leg `0x43252` -> producer `0x40DF0`; e11 hook `0x43254`; stager `0x42C0A` | narrow carrier `0x0880C57C` (clean art) | EN queue `0x0057` stride 7; bars = stager geometry (BandDataPatch) | shots197/zoom_pill_f1700.png; pass 196 queue slice `0x2FFB8` |
| saved-name display | [inference] layout-routine family re-reads 13-byte field `0x0201B750` | same full-width units -> narrow leg after the same conversion | none at record level (confirmed buffer identical) | pass 196 item 5 buffer slices; save round-trip `0x2910` |
## Notes for the coordinator
- The e13 stage-row prose in docs/text-index.tsv still says cave 2 is "a byte-identical copy of the
  0x08FFFE00 cave"; `textindex.check()` passes (e13 claims `*` ranges) and the prose update was
  outside the mandate's commit glob, so it is left for the coordinator.
- Commit glob per mandate: patches/code_namepitch.tsv + tests/test_name_narrow_pitch.py + this
  entry + the status line only. tools/sim_chain.py and tools/glyphsrc.py carry BandDataPatch's
  uncommitted edits and must not be included.
## Next
Coordinator build + stage-row gate, then the commit. BandDataPatch (work/p195/) owns the pill
geometry; the saved-surface on-screen proof is gated on a recorded save existing.
Entry: this file.