## Pass 08 - phase 5 marker insertion the text to screen loop (2026-11-25)

**The text -> screen loop is closed end to end**: `tools/textins.py ROM --en text/EN --out
SCRATCH` encodes `text/EN/*.tsv` overrides (`slot<TAB>english`, cp932+NUL), places them together
into the largest 0x00 cave (`runs_of` imported from `tools/freespace.py` - the `0xFB4488` tail
wins), rewrites each slot u32 to `0x08000000|new_offset`, and writes a scratch ROM. JP bytes are
untouched, so `textex reassemble` stays byte-exact against the base.

The marker: the confirm dialog's engine buttons. `text/EN/slots.tsv` overrides the
**record-embedded slots `0x6FB608` -> YES** and **`0x6FB60C` -> NO** (they pointed at
`0x6FB5FC` はい / `0x6FB601` いいえ). Proof frame: `mgba_run.py work/qa/marker/scratch.gba
--route tools/routes/confirm_dialog.txt --shot 1010` - the shot **reads YES (highlighted, ♪
cursor intact) / NO** with no glitch. Pinned by `tests/test_textins.py` (repoint u32s, cp932
decode at the new offsets, placement >= `0xFB4488`).

How the pair was found matters: it is in no `text/` table (the 101-table corpus does not reach
it), the question string `0x081C00` is sprintf'd by code separately from the buttons, no button
SJIS bytes exist in wram/iwram while the dialog is up (the renderer reads ROM directly), and
disassembly of the dialog handler only exposes the sprintf call. What worked: enumerate every
NUL-exact はい/いいえ pool pair (8 candidates), patch-in-place sweep, one f1010 shot per
candidate (~1 s each) - exactly one changed the frame. Batch consequence: engine strings need a
**slot-keyed** overlay (this format covers table slots and record-embedded ones alike), and each
dialog question ships its own はい/いいえ copy, so the batch must override every copy's slots.
Details + gotchas in `docs/re/text.md` (Phase-5 marker).
