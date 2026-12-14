## Pass 127 (2026-12-13): the name run is left-anchored at the template x origin so the shift patches the template byte and the caret base

## The complaint

On the name-entry screen the typed run (and its caret) sat too far right inside the pill: at
1/3/6 chars the run ink started at x=145 while the pill inner face is x~122-229 (measured off
the v0.7 proof frames in `work/qa/namedouble/`), so ~6 px sat empty at the left and at 6 chars
the caret ink [228,237] crossed the right face edge (~229). The user asked for the beginning
of the entry field, with the cursor, to move LEFT within the pill.

## What the scout brief got wrong, pinned on scratch

The brief carried two UNVERIFIED beliefs: that the run is CENTERED by the layout fn at
0x08040E84-0x08040E8E, and that field 0x18 of the scene object was the caret-x. Neither holds
for this screen:

- The centering path in the run-layout fn (0x08040DF0) is gated by `obj+0xD2 bits 0-1`
  (0x40E22-0x40E32). The name printer object (0x0202FFB4) has +0xD2 = 0, so the fn takes the
  LEFT path at 0x40E32/0x40EB6: no width is ever subtracted. The run is left-anchored, and the
  measured start is the constant 145 at 1, 3 and 6 chars (pitch 14, ink 11 wide).
- The caret is object-table handle 4 (table 0x0201D9D8, stride 0x34), not a field of the scene
  block. Per keystroke the input handler writes handle 4 x = 0x90 + 14*counter at
  0x370F4-0x3710C (the 0x90 immediate is the halfword at 0x37108; the pitch-14 sequence is
  0x37102-0x37106). Verified exact: measured caret ink starts 158/186/228 at 1/3/6 chars.
- The run's x comes from the printer object fields +0xC4 (x origin) / +0xC6 (y origin) and the
  pitch from +0xCC (=14). ramwp write-watchpoint on 0x02030078 (obj+0xC4) hit 3x at f777: the
  scene-init copier at 0x08040BC0 copies a contiguous template from ROM 0x086FB5BC into
  obj 0x0202FFB4 +0xC4..+0xD3 (`91 00 19 00 | 04 00 01 00 | 0E 00 0C 00 | 02 00 00 00`).
  The layout fn's per-record writer is 0x40EC8-0x40EE6: `ldrb [obj+0xC4]` -> record byte +2,
  `ldrb [obj+0xC6]` -> +3, pitch +0xCC per glyph. The record layout words in WRAM pack
  (y<<8)|x (0x1991, 0x199F, 0x19AD, ...), matching the measured ink starts 145+14k.

So the two vectors that move text+caret together are per-object data, not shared layout:
the template x byte at 0x086FB5BC and the caret base halfword at 0x08037108.

## The patch (patches/code_namefield.tsv, stage added to build.py GFX_STAGES)

- 0x37108: `9031` -> `8231` (caret x base 0x90 -> 0x82, i.e. -14).
- 0x6FB5BC: `9100` -> `8300` (template x origin 0x91 -> 0x83, i.e. -14).

One glyph pitch (14) left, both vectors, so the caret stays glued at the same +3 px gap from
the last ink end. 6-char run ink [131,211], caret ink [214,228] inside the face (~229); left
slack 9 px (131 vs 122). The pitch (+0xCC = 14) and the caret multiplier are untouched: the
concurrent narrow-name work owns 0x6FB5CC (advance) and 0x37102 (caret multiplier) and
composed cleanly (its message of the same day: "your shift moves start+caret base, my
multiplier tightens pitch+caret slope").

## Proof (work/nfld/proof.gba = gfx_scratch replay of every stage incl. code_namefield)

- name_entry_type shots 1180/1215/1275: glyph spans [131,141] / [131..169] / [131..211]
  (was [145,155] / [145..183] / [145..225]); caret ink starts 146/172/214 (was 160/186/228) -
  same +3/+3/+3 gap from last ink end as v0.7.
- name_overflow7 (press-7 flash) shots 1260-1400: proof-vs-v0.7 pixel diff confined to the
  pill band x131-239 y24-38 - the flash frame moved with the field, nothing else.
- menu.txt f1600/f1700 and the name_commit menu frame: proof vs v0.7 PNGs byte-identical.
- name_commit f1400/f1460 and options-route f2600 diffs are the name pill itself (the pill
  stays on screen behind the confirm dialog; the options route sits in the name-change field
  at f2600) - same printer object/template, consistent shift, not an unintended move. The
  dialog box and the options chrome are untouched.

## Residual risks

- The 16-slot copier (0x40BC0, stride 248) copies this template into 16 printer slots; any
  surface reading slot k with this template shifts the same way. On-screen diffing found only
  the name pill / name-change field.
- If the narrow-name pitch tightening lands first, the caret gap changes (caret slope 7 vs
  ink pitch 7 was already their vector to tune); the -14 base shift composes either way.
