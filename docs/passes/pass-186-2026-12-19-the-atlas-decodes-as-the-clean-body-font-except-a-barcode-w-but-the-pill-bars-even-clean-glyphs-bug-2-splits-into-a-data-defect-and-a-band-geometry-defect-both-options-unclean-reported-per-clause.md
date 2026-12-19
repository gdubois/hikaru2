## Pass 186 (2026-12-19): the atlas decodes as the clean body font except a barcode W but the pill bars even clean glyphs - bug 2 splits into a data defect and a band-geometry defect, both options unclean, reported per clause
## What happened
Pass 185 pinned the band writer (engine code, per-code ROM art slices `P=u32[rec+8]`,
`rec=0x03007DAC`) and stopped per its clause: "report writer + formula - patch design is the
next slot's call." This slot is that next slot. It measured the atlas art and the rendered
pill side by side and split open bug (2) into **two independent defects**, then evaluated the
ticket's option A (repoint `P`) and option B (store-site cave) against the measurements.
Neither is cleanly scoped, so the slot stops per the ticket's clause 3 ("report writer +
geometry measurements and stop; do not fabricate a route or a fix"). No TSV, no build, no push.
## The atlas geometry, pinned by direct ROM decode
The narrow carrier base is `0x0880C57C`; per-code slice `P = base + 36*code` for the narrow
codes `0x20..0x7E`. This reproduces pass 185's live measurement exactly: `P(W) =
0x0880C57C + 36*0x57 = 0x0880D1B8`. Each slice is **6x12 pixels, 2bpp, 3 bytes per row over
12 rows, low nibble = left pixel, tone values {0,1,2,3}** (pass 185's "2bpp pixel data,
nibbles {0,1,2,3}, low nibble = left pixel").
Decoding every ASCII slice straight off the base ROM (`rom/Hikaru no Go 2 (Japan).gba`,
file offset `0x80C57C + 36*code`) yields a **clean, correct body font for all of `0x20..0x7E`
except `W`**. Spot checks (this slot): `A`/`H`/`I` decode to legible upright glyphs; `W`
(`0x57`) decodes to a **vertical barcode** - alternating `OoOoOo` columns narrowing toward
the bottom - not a W glyph. Full contact sheet: `work/p186/atlas_ascii_contact.png`.
## The rendered pill distorts even the clean glyphs
Vision crops on the current build (`work/p186/crops/`):
- **all-A leg** (`allA_full1600_x4.png`, `allA_top_x6.png`): the composer pill renders six
  glyphs as **compressed vertical bars with a small hat/apex** - a distorted `A`, not the
  clean `A` the atlas holds and the keyboard right below renders cleanly.
- **all-W leg** (`allW_top_x6.png`): six **compressed bars each carrying a magenta top-row
  cap** - the barcode `W` collapsed to a bar, its tone-3 top row remapping (shape 3 -> tone 9)
  onto the magenta palette entry (the "ink cap" artifact of pass 175).
- **keyboard / body** (`kbd_full_x5.png`, `kb_row*_x8.png`): the upright half-width set, clean.
So the atlas *data* is correct for every glyph except `W`, yet the pill *renders* the clean
glyphs wrong. The glyphs sit at the correct advance (pass 154/155's X pitch holds) but each is
drawn ~2-3 px wide - a width/stride error in the narrow path, not the X pitch.
## The split: two defects
- **Defect 1 (data)**: the `W` slice at `0x0880D1B8` is corrupt (barcode, not a glyph). This is
  the data-level cause of the "all-W bar" symptom. It is unpatched original-game data (pass 185:
  the atlas region is byte-identical base-vs-build), so the translation inherited it.
- **Defect 2 (rendering)**: the narrow band packing / blit geometry distorts *every* glyph,
  clean included (`A` -> bar-with-hat). This is the cause of the universal bar. Pass 173 already
  measured the symptom in the band: "JP band = 8 B rows + clean pill; EN band = 3 B/row +
  striped bars" - the narrow band content is wrong, so the defect lives at or below the store
  site, not in the slice bytes. Which exact stage (band assembly vs DMA blit read geometry) is
  not pinned this slot; an all-A band dump (the new route now exists, below) is the next probe.
## Option A (repoint P to a body-font slice): not available, twice over
1. `P = u32[rec+8]` is **engine-computed in IWRAM** (`rec=0x03007DAC`), not a ROM data table -
   there is no static entry to repoint (pass 185 established the writer is engine code).
2. Even with a table, the atlas slices **are** the body font (verified clean for all ASCII
   except `W`), so "repoint to body font" is a no-op for the clean glyphs. The only data defect
   is `W`, and that is fixed by repainting the slice in place, not by repointing. The body/
   keyboard tiles the engine uploads are a different geometry from the 6x12 nibble slices the
   composer's inner loop consumes, so there is no matching body slice to land on either.
## Option B (store-site cave at 0x08042C06): not cleanly scoped
A cave consuming "body-font tile geometry" would have to emit the *correct* narrow band words.
The store site already writes tone-remapped slice data; defect 2 is that the narrow band is
packed/consumed wrong (3 B/row striped vs the wide path's clean 8 B/row). Producing the correct
replacement requires RE of the display read geometry (the DMA3 row-copy blit and the VRAM tile
layout it targets), and the prior drawer-side attempts in this direction were built and reverted:
pass 174/178 (PillNarrowBlit narrow restage) and pass 183 (printer hooks reverted, dialog
regression). Without a pinned band format the cave would be a fabricated route, which clause 3
forbids.
## Disposition
Per clause 3: **report the writer + geometry measurements and stop.** Bug (2) stays OPEN with
the split above. Closure still requires the "VRAM is not a test" bar (route + per-step frames +
LLM vision read of every step shot on every name surface) after a real fix lands.
## Leads for the next slot
- **(a) Repaint the `W` slice**: construct a proper 6x12 W glyph at `0x0880D1B8` (a gfx stage).
  Necessary for the all-W surface but **not sufficient** - defect 2 still bars every glyph.
- **(b) Pin the narrow band geometry**: dump the band (`0x020329D8`) on the all-A leg (route
  below) and contrast the clean-`A` band words against the wide path's clean 8 B/row format to
  locate the width/stride error; that is the rendering fix.
## The all-A leg (change #4)
`tools/routes/name_alnum_all_a.txt` (this slot, committed here) walks the cursor to the
keyboard home column and types six `A`s, then runs name_commit's proven OK dance. Frame map in
the route header: cursor-on-`A` proof f1490, pill all-A f1600, confirm dialog f1760/f1800. This
gives the vision-proof set the ticket's proof list needs for the alnum[0] glyph on every surface.
## Checks
- `python -X utf8 tools/splitstatus.py --check` green (this entry + the status line + the route).
- No TSV, no build, no push. Docs + route only.