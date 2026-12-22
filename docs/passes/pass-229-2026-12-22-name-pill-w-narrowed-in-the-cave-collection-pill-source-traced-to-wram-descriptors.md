## Pass 229 (2026-12-22): name-pill W narrowed in the cave; collection pill source traced to WRAM descriptors

Two defects from the pass-227 vision gate (60 FAIL), family 1.

### (a) Name-entry pill: six `W`s fuse into a zigzag

The pillunshear cave (`tools/mk_pillunshear_cave.py`, stage
`patches/code_pillunshear.tsv`) redraws the pill band from the name atlas.
`W` is 6px wide at atlas pitch, but the cave's layout advances each glyph
by 4px (`x = 3 + k*4 + n`, `n` = atlas pixel 0..5), so consecutive `W`s
overlap by 2px and fuse into a zigzag strip. The spill handlers already
dropped edge pixels for `W` (flag = `0x10000000` bit in the glyph pointer
`P`), but the main `.synth6` path did not.

Fix: `.synth6` skips atlas pixels `n=0` and `n=5` when the `W` flag is set
(`cmp r1, #1; blo` / `cmp r1, #5; beq`), narrowing the drawn glyph to
4px. The flag is read from `P` inside `.synth6`, after its
`push {r0-r2, r4-r7, lr}` and before `ldrb r6, [r3, #2]` clobbers `r6`,
saved on the stack, and reloaded each `.n_loop` iteration (the parity
test overwrites `r2`).

First attempt read the flag in the caller into `r2` before `bl .synth6`;
that clobbered the row counter `r2`, and `.synth6`'s pop restored the
flag value, not the row - infinite row loop, white screen on the first
pill write (entry hit once at f786, `.restore` never reached). The
in-`.synth6` flag read removes the caller clobber entirely.

Proof (scratch only, `work/gfx/p229/fix2.gba` via `tools/gfx_scratch.py`
replaying the pipeline; no `build.py` run):

- `name_entry_type` f1300/f1700: 53 colors (white-screen regression was
  11). Pill zoom `work/gfx/p229/fix2_pill1300_zoom.png`: six separated
  4px `W`s, no zigzag.
- `name_entry_distinct` f1700 (`WXY345`): clean, 45 colors,
  `work/gfx/p229/fix2_distinct_zoom.png` - non-`W` glyphs untouched.
- Scoped tests: `tests/test_pillunshear_pairs.py` 4 passed, including
  new `test_w_flag_read_inside_synth6_not_before_bl` pinning the
  flag-from-`P` / stack-reload shape and the absence of a caller flag
  read.

### (b) Collection menu pills: source found, fix pending the drawer

The top pill `茶石コレクション` is not a ROM string: no cp932 byte-string
hit and no little-endian u16 SJIS code-sequence hit anywhere in the JP
ROM. It is not a plate either (`gfx_collection_banners.tsv` covers BG
plates only). The small pills already draw English codes (sheared), so
all three are pill-composer-drawn from WRAM descriptor slots at
`0x0202FFB4` (stride `0xF8`, 16 slots) - the staging copy at `0x08040BC0`
copies 12 bytes/slot from the descriptor source into the slot, with
fields at `+0xC4`/`+0xCC`/`+0xE4`/`+0xEE`. The top pill's JP codes are
loaded into those slots at runtime; the ROM table that writes them is
still being traced (DrawerHunt, drawer family). The shear itself is the
same drawer re-deriving glyph x instead of trusting layout records
(pass-226/227 family 1), not a cave width issue.

No collection stage change in this pass. Next: descriptor-writer address
-> top-pill code-table edit (JP codes to ASCII) + drawer advance fix,
then collection f3450/f3600 scratch proof.
