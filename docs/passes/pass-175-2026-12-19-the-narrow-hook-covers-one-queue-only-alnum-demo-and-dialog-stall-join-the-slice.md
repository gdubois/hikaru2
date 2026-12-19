# Pass 175 (2026-12-19): the narrow hook covers one queue only - alnum, demo and a dialog stall join the slice

## What happened
Pass 174 landed the drawer-side narrow restage (hook at 0x405C2, cave, carrier slices) and
the build (sha de89a3f7) renders composer-mode typed glyphs clean. This coordinator pass
drove the pass-170 vision inventory rows and the bug-2 surfaces on that build and found the
fix is one queue deep, plus a regression the hook introduced on the confirm path. Docs and
probes only from the coordinator; the fix slice was widened and re-dispatched (DemoPillNarrow).

## Findings (all on build sha de89a3f7 == work/gfx/p174/scratch.gba)
1. **Alnum mode bypasses the hook.** Route `tools/routes/name_alnum_confirm.txt` types six
   W in alnum mode (select presses switch rows); the count byte 0x0202A9C0 reaches 6 by
   f1500 (ramdump wram reads, `--ramdump` byte reads per pass-164 gotcha), yet the pill band
   at f1500/f1540/f1580/f1620/f1660/f1700 is 6-7 uniform vertical bars + cursor
   (`work/qa/vision/probe_confirm/bisect/`, zooms `work/qa/vision/zoom/bis_*`). Composer mode
   (`name_entry_type_late`) is clean on the same build: the hook intercepts only the
   composer queue. The earlier clean-W proof (`work/qa/mgba/p174/alnum40/scratch_gba_f001580.png`)
   was a JP-base+patch ROM, not the build - it never proved alnum on the build.
2. **Idle demo string is bars on the build.** Same band, pre-press: JP shows clean ぬぬぬぬ
   kana (`work/qa/vision/zoom/jp_f001300.png`), the build shows bars. Third narrow surface
   feeding the same drawer.
3. **Ink artifact on clean glyphs.** In every clean narrow render the TOP pixel row of each
   glyph is magenta/pink while body text is white: the 2bpp carrier art's index-3 nibbles
   land on a magenta palette entry in the pill band. "Render exactly like the rest of the
   text" includes ink; in scope for the slice.
4. **Regression: the hook stalls the confirm dialog.** A/B on route `name_alnum_confirm`:
   - nohook (`work/qa/vision/repro/nohook.gba`): f1700 = dialog open WITH text
     ("Name: WWWWWW" / "Is th" typewriter mid-line; wide Ws expected unhooked),
     f2000 = back at mode menu (commit done). JP base: commits by f1700.
   - hooked build: f1700-f3100 FROZEN - dialog window open but EMPTY, pill bars, identical
     state across 1400 frames (`work/qa/vision/probe_confirm/deep/`).
   The confirm dialog's name-line staging shares the intercepted path; the cave's narrow
   assumption corrupts the wide caller. The hook must restage narrow only for the pill
   drawer call and pass every other caller through unchanged.
5. **Inventory row `name_confirm_dialog` is stale on the build.** Its shot frames
   (f1700) show the empty dialog window on the hooked build and the route tail never
   produces dialog text there (finding 4); on nohook the settled text frame is inside
   f1700-f2000. The row must be re-rooted to the settled-text frame after the fix lands
   and the battery re-driven; its frames in `tools/qa_tour.py`/inventory tsv are wrong for
   any build until then.

## Dispatch
DemoPillNarrow (task agent, scratch-ROM proof per the Rendered-text proof rule) owns the
widened slice; acceptance now five surfaces, all vision-read on the hooked EN scratch:
composer-mode typed glyphs clean narrow; alnum-mode typed glyphs clean narrow; idle demo
string clean narrow Latin; glyph ink = body-text white; confirm dialog regression gate
(text visible, commit to menu by ~f2000, dialog name line at narrow pitch per pass 155).

## Files
Probes: `work/qa/vision/probe_confirm/` (bisect, deep, jp, nohook runs + wram dumps),
zooms `work/qa/vision/zoom/` (bis_*, deep_montage, jp_confirm_montage, nohook_confirm_montage,
alnum40_f001580, probe_f001750). No ROM/text/stage change by the coordinator.