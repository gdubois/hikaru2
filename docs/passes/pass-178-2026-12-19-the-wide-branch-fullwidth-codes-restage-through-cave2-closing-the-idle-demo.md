## Pass 178 (2026-12-19): the-wide-branch-fullwidth-codes-restage-through-cave2-closing-the-idle-demo
## What broke
The idle demo string on the name-entry pill (route `name_entry_type`, f1200-f1320)
rendered as ~7 uniform vertical white bars on the EN build while the JP base showed
clean kana. The demo feeds the same drawer band the pass-174 narrow hook restages. Forensics (this slot): the scene block at 0x0202A9A8 carries the demo codes as
u16 LE - EN `82 76` x8 (fullwidth W), JP `82 ca` x4 (kana) - written per typewriter tick;
codes > 0xFF take the wide branch at 0x405A2, whose resolver (0x0800A094, param 2) has no
wide carrier art for fullwidth Latin, so the stager lands padding and the pill shows
uniform bars. The bar bytes are DMA-fed into the band (no CPU write watchpoint fires),
which is why pass 176 read the band as empty pre-typing.
## The surgery
`patches/code_pillnarrow.tsv`, two rows on top of the pass-174 shape:
- 0x405A2 (4 B): the wide-branch prologue (`0c20 b080` = `movs r0, #0xc` /
  `strh r0, [r6, #4]`) is replaced by a thumb `bl` (7df12ffa) to cave2.
- 0x1BDA04 (342 B, was zeroed ROM): cave2 scans a code->ASCII map (fullwidth 0x8260-0x829A
  -> A-Z, 0-9, a-z, terminated by a 0x0000 pair); on a hit it restages the narrow carrier
  slice with the pass-174 recipe - narrow record header (w=6, h=12), resolver param 5,
  36 B slice bit-spread into band 0x020329B8 + slot*64 as 4 B rows at 6 px pitch - mirrors
  `[r6,#0x12]` and `[sp,#0x3d8]`, pops r4 (leaving the same two saved halfwords r7/lr on
  the stack as the proven cave) and branches to the consumer tail 0x405EA; on a miss it
  replays the wide prologue and returns to 0x405A6, so every other wide caller (real
  kana) is byte-untouched. Assembled by `work/gfx/p175/asm_cave2.py` (keystone +
  capstone round-trip).
The map is keyed on the code, so the demo (8x 0x8276) restages as narrow W; JP kana
codes miss the map and keep the wide path.
## Proof (Rendered-text rule, scratch `work/gfx/p178/scratch.gba`)
Cold-boot route `tools/routes/name_entry_type.txt`, shots f1200/1220/1240/1260/1280/1300/
1320 (`work/qa/mgba/p178/demo/`, 8x NEAREST zooms `work/qa/mgba/p178/zoom/`), every shot
vision-read: the demo typewriter walks 2, 3, 4, 6, 7, 8 narrow W glyphs with the cursor
circle riding after the last glyph - no bars at any step. Type-late leg
(`tools/routes/name_entry_type_late.txt`, f1300/f1301, `work/qa/mgba/p178/late/`): typed
composer glyphs clean on the same face. The magenta top pixel row on every narrow glyph
is the pre-existing ink-cap surface (pass 175 finding 3), identical on the typed leg, not
a regression of this patch.
## Scope and Open
Scope = the idle demo surface only (plus the composer leg preserved clean). The
confirm-dialog stall and the alnum bar surface are NOT claimed and stay open on the
built ROM (coordinator vision, sha f4f286e: f1700 dialog bubble empty, alnum pill carries
the bar stripe at f1700-f2000, the accept at f1732 does not commit and f1900 == f2000 is
a frozen input screen while the nohook baseline commits by ~f1790) - that is the
pre-pass-178 open state, not a pass-178 regression. Next slice: the record-gated dialog
attempt (r6 range gate + correct replay of the overwritten bl). The ink cap (surface 3)
is unchanged and open.