## Pass 150 (2026-12-15): the cave remap had two bugs - the ascii halfword offset and the walk step - and every name surface proves narrow

## What the user reported
Playtest round 7, three savestates: (1) `name_discrepancy.ss0` /
`name_discrepancy_2.ss0` - typing the first letter shows THREE glyphs in the pill, and
what is typed, what shows in the pill and what gets registered disagree; (3)
`not_narrow_render.ss0` - the player name still renders wide, not the narrow body font
the rest of the text uses.

## Root cause: two bugs in the pass-148 cave walk (`tools/queue_hook.py`)
The queue-level remap (cave at 0x0816AC88, table 0x08E2246C) walked the 0x0202FFB8
queue wrong in two independent ways:
1. **Wrong halfword**: `ldrh r4, [r3, #4]` read the NEXT pair's wide key instead of the
   ascii halfword at `[r3, #2]` - so every "remapped" record was written back WIDE.
   The pill name therefore stayed wide art (bug 3) no matter what the table said.
2. **Wrong step**: the queue records are 4 bytes (code u16 + an x,y halfword). The walk
   stepped 2 over the slot offsets and stopped at `#12`, i.e. it walked the x,y
   halfwords as codes and covered only the first two records. Records 3-5 - and the
   producer's trailing-space pushes - never got remapped. Those leftover WIDE space
   codes are the phantom glyphs: one real keypress pushed char + trailing spaces, the
   char remapped (once bug 1 was fixed) and two wide spaces survived = the 3-glyph pill
   (bug 1), and the typed-vs-pill-vs-registered mismatch (bug 2) was the same junk
   visible on one surface only.
Fix: `ldrh r4, [r3, #2]`, step 4, bound `#24` = the six code16 slots of the six 4-byte
records. `patches/code_queuehook.tsv` regenerated (`tools/queue_hook.py tsv`); the
buffer and the save stay WIDE, old saves render narrow through the same chain.

## On-screen proof (scratch `work/p150/proof.gba`, mgba_run)
- **Pill**: one keypress = one narrow glyph, no phantoms; typed char == pill char.
- **Confirm dialog** (`name_commit.txt` f1400): `Name: WWW.` narrow, equal to the typed
  name; layout-buffer dump at f1400 shows the name records as WIDE codes (0x8276 x3)
  while the pixels are narrow - the layout/blit path already draws these codes as body
  art (post-e04 classification).
- **Story bubble ① expansion**: poked line `0x7246A8` ("Oh, ①. Welcome.") via the
  campaign_story cursors, name copies at 0x0201B750/52/54 poked to 0x8276 at f900;
  shot f5215 shows the first expanded name glyph as narrow body art inside the blue
  bubble. The bubble goes through the same layout buffer 0x0202FA78 (ramwp.md line 19),
  so the ① expander's records render narrow like the dialog's.
- Verdict: bug 3 is closed on every surface that shows the name - pill (queue 0x2FFB8,
  via the hook), confirm dialog and story bubble (layout buffer 0x2FA78, narrow by the
  layout path), file-select (pass 147 run 20). The two layout paths behave differently:
  the queue path renders wide codes as wide art (that is why the hook exists there);
  the layout-buffer path renders wide Latin codes as narrow body art.

## State at pass end
`patches/code_queuehook.tsv` + `tools/queue_hook.py` changed; `build.py` is BLOCKED on a
lock: the user's own mGBA (their Windows build, PID observed live) holds
`build/Hikaru no Go 2 (English).gba` open - open('wb') gives EINVAL and remove gives
EPERM through drvfs, and killing the user's running session is not an option. The stage
gate reads the built ROM, so build + pytest + commit follow the moment the lock lifts.
No release: BPS + GitHub still wait for the user's go (v0.8 object held).