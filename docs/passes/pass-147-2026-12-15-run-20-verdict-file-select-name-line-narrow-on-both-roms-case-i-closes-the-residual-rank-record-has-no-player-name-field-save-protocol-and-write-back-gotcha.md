## Pass 147 (2026-12-15): run 20 verdict - file-select name line narrow on both ROMs (case i) closes the residual; rank record has no player-name field; save protocol and write-back gotcha

Run 20 (NarrowRemap18 continuation) closed residual (c) of pass-146: the two unobserved
name surfaces - the file-select/LOAD list and the rank-record screen - on the
doubling-patched English scratch (`work/nameremap/scratch_en19_real.gba` = English ROM
+ queue_hook pokes with the real 78-pair table).

**Save-creation protocol.** name_commit6 on the patched scratch writes the name save;
freeplay_quit (in-match 中断 auto-save) then writes a recorded save. `mgba_run --sav`
WRITES THE SRAM BACK AT EXIT, so every leg runs on a byte-kept copy of the input save
(r20: savA3_keep / savB3_p / savB3_b). The first protocol iteration shared one file
across legs and cross-contaminated it - rerun clean. Gotcha landed in
docs/skill-gotchas.md + the `--sav` help text.

**LOAD / file-select leg: case (i), CLOSED.** `reload_load.txt` body verbatim WITH a
recorded save reaches the FILE SELECT list at f2400 (map pinned in the route header:
title f240; menu live ~f1200; FREE GAME highlight ~f1400; entry ~f1800; LOAD
~f2000-2200; A ~f2300; list f2400-f2600). The record name line = 8 narrow body-W
cells (8 px cell: 7 px ink + 1 px shadow; references: wide W = 16 px cell on the base
pill, dialog narrow row = same 8 px cell). Patched vs unpoked base: pixel-identical at
f2400/f2600 AND at the interrupt-slot variant f7500 (diff bbox = (195,113,214,132),
the slot-badge region only). The surface renders the saved name NARROW natively on
both ROMs - the queue remap neither changes nor needs to touch it; pill-narrow +
dialog-narrow + file-select-narrow is CONSISTENT. pass-146's named risk (a
wide-printer file-select showing pill-narrow + file-select-wide) did not materialize.
The run-19 "misfire to name entry" was save-content dependent: with a name-only save
the LOAD list is empty and the route's presses land in name entry (~f1300).

**Rank-record leg: VOID.** rankrec body verbatim with a save present reaches RECORDS
by f2800; the screen carries NO player-name field at all - opponent VS rows + HOLOOO
lines + right panel (portrait / RANK / TOTAL / W-D-L) only. Nothing to observe,
nothing to fix (shots r20/rk_p f2800 + right-panel zoom).

**Process gotcha that burned the run.** `work/nameremap/scratch_en19.gba` is the PLAIN
English copy - the patched builds carry the `_noop` / `_real` suffixes (remap table at
file offset 0xE2246C: zero vs `40812000...`). The first sweep of this run ran the
plain file by mistake and read its base-identical frames as evidence of "no effect";
re-run on `_real` after verifying the table bytes. Gotcha landed in skill-gotchas.md.

**Verdict.** The narrow-name feature is proven end-to-end on every surface that
renders the name: entry pill (narrow via the queue remap), confirm dialog (natively
narrow), file-select/LOAD list (natively narrow), rank record (no name field). Save
side stays wide by design; old wide saves render through the same chain (the producer
parse handles both lead styles). Not shipped - ship decision is the user's. No
residuals known; no stage-TSV changes; code/pokes only.