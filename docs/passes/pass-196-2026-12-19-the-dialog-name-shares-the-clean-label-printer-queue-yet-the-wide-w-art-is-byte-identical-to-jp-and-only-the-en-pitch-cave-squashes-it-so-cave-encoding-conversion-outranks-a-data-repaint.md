## Pass 196 (2026-12-19): the dialog name shares the clean label printer queue yet the wide W art is byte-identical to JP and only the EN pitch cave squashes it, so cave encoding conversion outranks a data repaint
## What this pass was
The defect-2 renderer-path recon slot (NamePathRecon). Assignment: attribute WHICH renderer draws
each of the three name surfaces (pill, confirm-dialog name line, saved-name display), pin where the
name characters' glyph indices come from at draw time, diff JP vs EN bytes for the same typed name,
and deliver a ranked patch plan (data-stage byte fix vs caller reroute to the body printer vs
record-encoding conversion) with falsification lists. No patches/ writes, no builds; probes only
under work/p196/ (EN scratch copy of the current build, JP base runs, queue/wram slices).
## What was established
1. **The dispatcher splits surfaces by object kind.** Function at `0x08043234`: `kind==1` -> leg
   `0x43252` -> producer `0x08040DF0` (composer producer family `0x40E90-0x40FB8`, queue
   `0x0202FFB8`); `kind 0/2/3` -> leg `0x4324C` -> layout routine `0x08040744`. The shipped EN
   queue hook rides the kind-1 leg (trampoline bytes at `0x43254` = `27 f1 18 fd` vs JP `fd f7 cc fd`
   = plain `bl 0x40DF0`). The dialog object is kind 0/3, so **the hook never fires on the dialog**.
2. **Pill surface (bars):** kind-1 producer + hook. Measured EN queue `0x0202FFB8` at f1500/f1700:
   `code=0x0057` x=131..166 **stride 7** (hook remapped 0x8276->0x0057, X adjusted). Measured JP
   queue at f1600: `code=0x8276` x=145,159,173,187 **stride 14**, renders clean wide W (JP f1500
   shot). So EN pill = narrow branch (code <=0xFF -> `A094(5)` base `0x0880C57C` + 36*code, clean
   body art) at 7 px; the remaining bars are the stager-chain corruption (pc `0x08042C0A`, band
   `0x020329D8`) pinned by passes 190/191 - that is the parallel BandDataPatch lever, not a glyph
   source defect. JP has no hook and renders wide clean.
3. **Dialog surface (name portion bars, "Name:" label clean):** kind 0/3 layout routine. Measured EN
   queue head `0x0202FA78` at f1700: `N a m e :  space` codes 0x45/0x61/0x6D/0x65/0x3A/0x20 stride 6
   (half-width path), then the name at `0x0202FA90`: `code=0x8276` x=44..74 **stride 6**. Measured JP
   queue `0x0202FA78` at f1600: `0x8276` x=8,20,32,44 **stride 12** (no halving - JP has no cave).
   Same queue, same printer object, same consumer family: the label chars are 1-byte ASCII (narrow
   branch, clean atlas), the name chars are full-width SJIS pairs (wide branch). The task hypothesis
   is confirmed at the producer level: same renderer, different code class -> different glyph source.
4. **The wide art is not the defect.** Wide base resolved from the bankbase table `0x0201D9B4[0]=
   0x087D6C20`: `A094(2)` base `0x087F3EF4`; bsearch table `0x08688A44` gives idx 141 for 0x8276 ->
   wide slice `0x087F669C`. Decoded 12x12 2bpp: a clean wide W with tone-3 pixels in the top row
   (the magenta cap source). The 72 slice bytes are **byte-identical JP vs EN** (probed). JP stages
   it at stride 12 -> clean; EN stages it at stride 6 (the namepitch cave: trampoline at `0x08040AA0`
   = `00 4b 18 47 39 fe ff 08` replacing JP `8e 20 40 00 50 44 00 88`, cave at `0x08FFFE38`,
   table `0x08E2246C` code->ASCII pairs) -> 12 px art overlapping at 6 px = squashed vertical bars
   with magenta caps. The dialog bars are a pitch artifact on clean art, not an art or stager defect.
5. **Record bytes do not differ.** Confirmed buffer `0x0202A9AE`(+0xF) measured on both ROMs:
   runs of `0x8276` u16 units. The fixed 13-byte save write at `0x0201B750` (pass-186 pin;
   docs/re/name-entry-doubling.md: 6 full-width chars + NUL) stores those units verbatim. There is
   **no JP/EN record-byte diff**; any EN-only bar on a saved-name surface is inherited from the
   EN-only cave halving when the surface rides the layout routine's wide path.
6. **Third surface scope.** Rank record has no player-name field (pass 147, void). The reproducible
   saved-name display is the file-select row 2 / card strip; it re-reads the same full-width code
   units. Its renderer was not probed this slot (no shipped-save name to drive on-screen; [inference]
   same printer family): the record-byte column is "identical", so its EN bars (if any) are M2
   mechanism, not record corruption.
## Evidence table
| surface | renderer (addr) | glyph source | JP/EN byte diff | probe resting on |
|---|---|---|---|---|
| name pill | kind-1 leg `0x43252` -> producer `0x40DF0` family; EN hook `0x43254`; render narrow branch `0x411E0` fam; stager `0x42C0A` | narrow carrier `0x0880C57C` (clean) | EN queue `0x0057` stride 7 vs JP `0x8276` stride 14; JP clean, EN bars = stager corruption | en/jp wram slices `0x2FFB8`; JP f1500 shot |
| dialog name line | kind 0/3 leg `0x4324C` -> layout `0x40744` (wide path `0x40A8E`, code store `0x40A9A`); render wide branch `A094(2)`+72*bsearch | wide carrier slice `0x087F669C` (clean 12x12 W) | codes identical `0x8276`; slice bytes identical; X stride EN 6 vs JP 12 (EN cave `0x40AA0`->`0xFFFE38`) | en/jp wram slices `0x2FA78`; ROM slice compare |
| saved-name display | file-select row 2 / card strip re-reads 13-byte field `0x0201B750` | same full-width code units -> wide branch | none at record level (confirmed buffer identical) | pass-186 watchpoint; buffer slices |
## Ranked patch plan (cheapest honest fix first)
1. **Record-encoding conversion inside the existing EN cave** (top pick). Extend the cave at
   `0x08FFFE38` (hooked at `0x08040AA0`): on a table hit (`0x08E2246C`), in addition to the pitch
   adjust, rewrite the record code16 at `[r6]` (store site `0x08040A9A`, r6 live at hook entry) to
   the table's ASCII value, so the consumer (`0x411E0` family, branch code>0xFF) takes the narrow
   leg and the name renders as clean 6x12 body glyphs at 6 px. Covers the dialog and every
   layout-routine surface (saved displays). Pill code side is already converted by the hook; the
   pill's residual bars are the stager chain (parallel slot) and are out of this option's scope.
   Save compat: display-side only; confirmed buffer + 13-byte write stay full-width; old saves and
   JP saves stay readable. Falsifiers: (i) dialog name still bars while its queue records read
   `0x0057` on the same clean chain as the label (label already proves the chain, so this would mean
   the name row's band geometry differs from the label's); (ii) the code16 store is not live at r6
   at hook entry (disasm this slot shows it is: `strh r1,[r6]` at `0x40A9A` precedes `0x40AA0`);
   (iii) a saved-name surface bypasses the layout routine and still bars after the patch.
2. **Caller reroute: convert code units at the string-composition site** (before layout `0x40744`
   sees them). Same end state on the dialog; costs locating the composition site (not found this
   slot; dispatcher has the single call at `0x4324C`) and a second byte site; does not help the
   pill. Falsifiers: composition site unfindable within slot budget; half-width path changes the
   label spacing the layout routine already proves clean.
3. **Data-stage byte fix (repaint wide carrier for full-width Latin).** Dead on arrival: the wide
   slice is clean and JP==EN identical (probed); the EN bars are a pitch artifact. Falsified by
   this pass's slice compare.
4. **Pill fallback: drop the hook remap, keep JP wide stride.** Makes the pill clean but WIDE, not
   half-width body glyphs - fails the requirement; listed only as the cheapest pill-clean option if
   the stager fix stalls. The half-width pill requirement additionally needs the stager chain
   repaired at the 7 px/4-slot geometry (passes 188/190/191 unbounded-risk territory) or a reroute
   to body-printer geometry at 6 px (cursor-stride change).
Proof cost ranking: option 1 is one cave edit + one on-screen route (dialog + a saved surface);
option 2 adds RE; option 4 is cheapest on-screen but wrong target.
## Next
BandDataPatch (work/p195/) owns the pill stager-input diff and the hook entry trace; this slot's
dialog attribution hands them the clean half: the pill's code side is already correct (measured
`0x0057`), so their fix space is geometry, not encoding. The cave conversion (option 1) is author-
ready at the addresses above; on-screen proof gate = dialog name clean + saved surface clean +
save-reload round-trip on a scratch copy.
Entry: this file.