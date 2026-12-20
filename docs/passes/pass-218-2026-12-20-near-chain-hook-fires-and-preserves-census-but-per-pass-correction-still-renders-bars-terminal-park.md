## Pass 218 (2026-12-20): near chain hook fires and preserves census, but the per-pass correction still renders white bars - terminal park

Slot: PillNear218 (task agent). No commits; no build/, qa_shots, or ROM writes.
Artifacts under `work/p218/` (ephemeral): builders, census/cave-bp logs, shot dirs,
pill crops. This entry embeds the load-bearing facts because `work/` does not survive.

## STEP 1 - mechanism gate: PASSED (the chain site is a viable hook site)

Hook 0x08042B42 (4 B: `ldr r5, [sp, #0x44]` / `lsls r5, r5, #2`, the head of the
window-base chain 0x08042B42-0x08042B6A) with a 32-bit bl to a NEAR cave at
0x08098F4C - a verified 260-byte zero run in shipped (0x08098F4C-0x08099050),
353,290 bytes (352 KB) from the site, inside T3 bl range. Cave replays ONLY the
displaced pair, then `bx lr` (`work/p218/build_p218_passthrough.py`,
`scratch_pt.gba`).

| Check | Result |
|---|---|
| Cave-bp at 0x08098F4C (name_entry_type, 1274 f) | 60 hits, LR `0x042B47` (site+4, Thumb) on every sampled hit (`cave_bp_pt.log`) |
| Census: bp 0x08042B4E / 0x08042C0A | 720 hits = 360 + 360, identical to shipped (`census_pt.log`) |
| Shots f1220 / f1300 / f1500 / f1700 vs shipped | Byte-identical PNGs at all four frames (`shots_pt/` vs `shots_ship/`) |

The site is not sensitive: a transparent passthrough preserves census and render.
Pass 213's "16-bit progression" verdict was the far-cave (16.4 MB) artifact, as
pass 216 suspected. The hook fires once per outer pass (60x); the 360 census hits
are the downstream inner loop.

## Pass-tag measurement at the hook (shipped, bp 0x08042B42)

60 hits; `[sp+0x2c]` takes values 16, 17, 18, 19, 20 (6/6/4/3/1-ish counts,
`tag_dist_ship.log`); `[sp+0x44]` varies 0-7 per pass, `[sp+0x64]` is 0 or 8
(`(r7-[sp+0x30])<<3`). Confirms pass 216's discriminator choice: `[sp+0x2c]`,
not `[sp+0x3c]` (136-171).

## STEP 2 - per-pass correction: census holds, render fails (both signs)

`work/p218/build_p218_fix.py`: same hook/cave, extended after the replay -
A/B (tag 0x10/0x11): `r5 +=/-= 4` (one word in the shifted `[sp+0x44]<<2`
domain feeding `r8`); C/D (tag >= 0x12): `[sp+0x64]` recomputed as
`(r7 - [sp+0x30]) * 6` instead of `<<3` (*8), pass 212's C/D extent note.
Both levers avoid loop bounds (`[sp+0x44]` is re-read as a loop bound at
0x08042BDC/0x08042BFC and `[sp+0x64]` is read only at 0x08042B52), so the
k8 census collapse is not reproduced:

| Build | Census (1274 f) | Vision, pill crops |
|---|---|---|
| `scratch_fix_p1.gba` (r5 +4) | 720 = 360 + 360 | f1300/f1700: white W-bars persist, plus a pink/black artifact glyph at the left (`crop_p1_f*.png`) |
| `scratch_fix_m1.gba` (r5 -4) | 720 = 360 + 360 | f1300/f1700: white W-bars persist, plus a pink artifact (`crop_m1_f*.png`) |
| shipped control | 720 | f1300/f1700: white W-bars (`crop_ship_f*.png`) |

Neither sign renders the typed name at 6 px pitch. The mechanism finding: this
hook site controls only `r8` (mask-table indexing at 0x08042BE0) and the
`r3` source pointer (via `[sp+0x64]`); the destination row coverage - `r12`,
set at 0x08042B1E before the hook - is untouched, so the A/B row-0 gap and the
C/D row shortfall survive. The pass-212 geometry model again does not survive
contact, this time at the chain site.

## Verdict

Terminal park (hard stop: render proof failed; proof-gate items - dialog
regression, save round trip, tests - not run). The near-cave mechanism is now
proven viable at the chain site (STEP 1), but no correction built on the
prescribed levers renders the pill. No code/TSV change ships; the ship gate
stays red. The dialog surface stays fixed (pass 197). Next move is the user's.
