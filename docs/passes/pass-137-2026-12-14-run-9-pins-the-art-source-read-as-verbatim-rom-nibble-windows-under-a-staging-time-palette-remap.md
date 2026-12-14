## Pass 137 (2026-12-14): run 9 pins the art-source read as verbatim ROM nibble windows under a staging-time palette remap

User-funded continuation (run 9, after run 8 / pass 136). INTERIM entry -
appended per pin as the trace proceeds (standing instruction: document as you
go). No ROM/text/stage change; the §6 scratch proof is NOT attempted until both
rules resolve with evidence; pitch rows 7321028/225542 stay UNSHIPPED.
Evidence logs in gitignored work/run9/ (a1_src.log = writer-hit SRC capture,
t_u8cons.py = binding consistency check). Probe: tools/glyphsrc.py (run 7
harness, extended in run 9).

### Harness correction (run 9, tool bug found and fixed)

`tools/glyphsrc.py` hexdump RAM branch double-indexed: `seg_of` already returns
the byte's segment offset, but the row loop indexed `s.u8[off + i]`, so row
byte i read memory[addr + 2i]. EVERY RAM hexdump from run 7 onward is corrupt
from byte 1 on (run 8's SRCBUF/VRAM/rec peeks included). The ROM branch and `rd_u32` were correct; the bandbytes.py NONE results are
word-level (WP hit `new=` fields) and stand. Fixed to `s.u8[off]`; binding
consistency checked independently (work/run9/t_u8cons.py: two separate `.u8`
accesses and a write round-trip agree at three IWRAM offsets). The run-8
observation `u32[0x0201D9B4] = 0x00007D20` is VOID: it is the first four bytes
of a CORRUPT hexdump row (row byte i = true byte 2i; true bytes 20 6C 7D 08
emit exactly the row `20 7D 00 00 00 00 00 00`), not an `rd_u32` read - see
the bankbase section below.

### Probe A (pin 2 remainder): the art-source read - RESOLVED

Method: ramwp write watchpoints over the SRCBUF glyph band
(`0x020329D8:0xC0:4`) on `tools/routes/name_entry_distinct.txt`, frames
1160-2560, pc-gated to the composite writer store (post-store pc
`0x08042C0A`); `--src` dumps the glyph record, the source pointer P and the
source window at each writer hit. 156 writer hits across the three press
frames in window (f1167/f1185/f1203), 124 with old=0.

The glyph record (rec, IWRAM stack `0x03007DAC`, built by the dispatcher at
the `bl` whose lr = `0x08042C87`) fields, measured:

| off | value (ぬ press) | role |
|-----|------------------|------|
| 0x00 | 0x0091 (145) | x pixel origin |
| 0x02 | 0x0019 (25) | y pixel origin |
| 0x04 | 0x000C (12) | w (slice pixel width) |
| 0x06 | 0x000C (12) | h |
| 0x08 | 0x087F7B24 | **P = art slice pointer (ROM)** |
| 0x0C | 7 | row-loop bound (sl) |
| 0x12 | 0x00A0 (160) | palette-domain parameter |

Source address rule (verified per hit, r6 = post-increment row counter at the
store pc, r9 = pixel column):

```
row   = r6 - 1 - (rec[0x02] - ytile0*8)      ; [sp+0x54] = pixel y in tile row
col   = r9 >> 4                              ; column pixel -> byte column
src   = P + 6*row + col - 4                  ; 6 = printer[0x58] = round(w/2),
                                             ;   4bpp row stride in bytes
```

The writer reads 5 bytes src..src+4 and extracts nibbles lo->hi per byte:
n0 = hi(b0) DISCARDED (m1[L] = 0xFFFFFFF0 for every L), n1 = lo(b1),
n2 = hi(b1), n3 = lo(b2), n4 = hi(b2), n5 = lo(b3), n6 = hi(b3),
n7 = lo(b4).

Composite transform (mask table ROM 0x08689D68, gate table 0x08689DA8, stack
words R<<4i for i=1..7, R = (rec[0x12]*3 + 6) & 0xF = 6 here):

```
staged_nib_i = (src_nib_i != 0) ? src_nib_i + R : 0     (i = 1..7)
staged_nib_0 = 0
staged_word  = old + staged_nibbles (mask-gated per nibble)
```

Numeric check (HIT 50): dst 0x020329E0, src = 0x087F7B29, bytes
00 30 01 30 02 -> shape nibbles 0,3,1,0,0,3,2 -> +6 on nonzero -> word
0x89007900 = staged, bit-exact. HIT 49-64 all consistent (staged nibbles only
{0,7,8,9} = shape+6).

**Verdict on run 8's three hypotheses**: (2) staging-time palette-domain remap
CONFIRMED - the source windows ARE verbatim ROM 4bpp atlas data (shape nibbles
0-3) and the remap +R is applied by the composite writer at staging time.
(1) compressed atlas DEAD and (3) transient decoded copy DEAD - the source is
the ROM cart itself, read window-wise by the writer. This explains run 8's
bandbytes.py 12-permutation NONE: staged words are source nibbles + 6, never a
verbatim byte transform of any ROM run.

P spread observed: 0x087F7B24 (press-1 code, 116 hits), 0x087F91EC (26),
0x087F97D4 (14) - all ROM cart. The code->idx bsearch chain (run 8:
0x080435CC over 0x08688A44) and the per-cell u16 idx cache (printer+0xF88)
feed the dispatcher that fills rec[8]; the idx->P arithmetic is non-uniform
(differences 5832 / 1512 between consecutive observed P) so it walks a table,
not a stride - a thin leg, not an art-rule blocker (the writer-side source rule
above is complete and measured).

### Bankbase catch (0x0201D9B4) - CLOSED (live, read by A094; pointer value DMA-installed)

- **Live on the route**: read WP on the slot over the name-entry window
  (f1100-2464) = 21 read hits, all post-read pc `0x0800A0A4` - the `ldr r0,[r2]`
  at `0x0800A0A0` of the A094 helper (`0x0800A094`: `r3 = u32-slot; r2 =
  (x>>28)*4; r1 = (x&0xFFFF)*4; bankbase = u32[r3 + (x>>28)*4]; return
  u32[bankbase + (x&0xFFFF)*4]`). So A094 runs 21x during name entry; the
  slot is not dead state.
- **Live value**: `0x087D6C20` - a VALID ROM pointer to a 9-word offset table
  (`0x4A70, 0xE390, 0x1D2D4, 0x32B5C, 0x33B5C, 0x3595C, 0x37D5C, 0x37D80,
  0x37ED0`), stable across every writer-hit peek f1167-f1203. Run 8's "invalid
  base 0x00007D20" is a corrupt-row misread (harness-fix section above).
- **CPU writers**: a single contiguous write WP f0-1200 (and chunked 0-750 /
  750-1200 / 1100-2464 windows) shows exactly two CPU writes, both at boot f1:
  (a) wrapper `0x0800A050` zeroes 9 words via `bl 0x0800A4CC` (`stm r0!,{r1}`
  loop, post-store pc `0x0800A4D4`, lr `0x0800A05D`); (b) 1-word copy helper
  `0x0800A06C` (`ldm r3!/stm r4!` loop, post-store pc `0x0800A080`) called with
  lr `0x080257DD`, src `r3 = 0x08687440`, count 1 - HIT-2 snapshot carries
  `r0 = 0x087D6C20` with `new = 0`. No further CPU write exists in f2-2464, yet
  the slot reads `0x087D6C20` at f1167: the pointer value is installed by a
  path invisible to CPU watchpoints (DMA/BIOS). The only ROM occurrence of the
  u32 `0x087D6C20` is `0x0868743C` - word[-1] of the copy source - so a DMA
  seeded at `0x0868743C` is the natural carrier. DMA catch NOT run (side leg);
  this is the remainder.
- **Relation to the art rule**: none measured. A094's return for code-sized x
  is `u32[0x087D6C20 + (code&0xFFFF)*4]`, which lands in nibble-data territory
  around `0x087F77xx` (code 0x82CA -> `u32[0x087F7748] = 0x23232230`, a
  nibble word), NOT the measured P pointers (`0x087F7B24` etc., direct ROM art
  windows at rec[8]). The art rule above does not consume the bankbase; whether
  A094's 21 calls sit on the pill art path (caret/preview glyphs?) or a side
  path stays a thin leg.

### Probe B (pin 5): consumer tile index - PENDING