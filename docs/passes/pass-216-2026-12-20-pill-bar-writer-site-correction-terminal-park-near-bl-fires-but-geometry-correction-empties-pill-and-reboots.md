## Pass 216 (2026-12-20): pill-bar writer-site correction - terminal park: near BL fires, geometry correction empties the pill and reboots

The per-pass row-offset correction (Decision 39/40) was implemented as
writer-site cave hooks and proven to fire, but applying it does not render
the typed name: the pill goes empty and the game reboots by f1300. Per the
hard-stop clause the branch parks terminal; the ship gate stays red and no
code/TSV change is committed.

### k7 recovery (prior agent, verified this pass)

`scratch_k7_stride6.gba` (hooks H1 @ 0x08042AD2, H2 @ 0x08042B30; caves at
0x08FF2774 / 0x08FF2794, ~16.45 MB away) census: 720 hits (0x42B50 x360,
0x42C0C x360, `work/p216/census_k7.log`). Hardware breakpoints at both cave
entries over `tools/routes/name_entry_type.txt` (1274 frames): **0 cave
hits**, and the displaced stores were skipped (`[sp+0x44]`/`[sp+0x64]`
stayed 0). k7 never fired - consistent with pass 215 (8/8 probe sites in
0x08042B42-0x08042C60 mis-transfer region-wide on the WSL mGBA core).
Vision read of `work/p216/crop_k7_f1300.png`: pill still shows the shipped
white bars (identical to `crop_ship_f1300.png`). k7 is dead.

### k8 probe: distance is not the cause; replay order is

A ring-bump probe with caves in the 0x08098F4C zero run (117 KB from the
sites) transferred: cave-bp hits at 0x08098F4E/0x08098F6E (9 each, correct
LR 0x042AD7/0x042B35), ring word incremented 1 -> 2 across entries
(`work/p216/k8_probe_run.py`, `k8_cave_bp.log`, `k8_cave_interior.log`).
Two defects in the probe design were found and fixed in the correction
build: (1) push-first replay wrote sp-relative stores to `[sp+0x34]` /
`[sp+0x54]` instead of `[sp+0x44]` / `[sp+0x64]` and broke the stager loop
(downstream census 126 vs 720); (2) the pass tag is `[sp+0x2c]`
(field0>>3, measured 16..20 at both sites; r2 = `[sp+0x2c]<<3` at H1),
not `[sp+0x3c]` (a pixel sum measured at 136..171 - k6's A/B test could
never fire).

### k8 correction: fires, slots correct, render broken

`work/p216/build_p216_k8.py` (`--k 6 --offd 1`): near caves, replay before
any register touch, `[sp+0x2c]` discriminator. Evidence:

| Check | Result |
|---|---|
| Cave-bp over name_entry_type (1274 f) | 0x098F4E x18, 0x098F6E x26 (`k8_cave_bp.log`) |
| Downstream census | 0x42B50 x157, 0x42C0C x156 (shipped 360+360; loop exits early) |
| Slot signature at 0x42B50 | `[sp+44]=4` (native 3, +1 correction applied), `[sp+54]=1`, `[sp+58]=3` preserved |
| Vision, f1220 crop | Pill empty except cursor dot - no glyphs, no bars (`crop_k8_f1220.png`) |
| Vision, f1300 / f1500 | Konami logo / copyright screen - game rebooted (`shots_k8/`) |
| Shipped control, identical invocation | Stays on name entry at f1300 with white-bar pill (`shots_ship_ctrl/`) |

The correction changes the geometry enough to stop the stager writing the
pill band at all and to crash shortly after the last keypress. The
pass-212 geometry model (A/B start one word late, C/D extent *8 -> *6)
does not survive contact with the writer sites; magnitude/sign variants
were not searched (one bounded variant family, per assignment).

### Verdict

Terminal park. No hook, table patch, or TSV change ships. The dialog
surface stays fixed (pass 197); the pill-bar defect remains the last open
defect, with the branch returning to the user. Proof-gate items
(dialog regression, save round trip, `tools/check.py`, commit-point ping)
were not run: the render proof failed first, and the abort-and-park
terminal fires on render failure.
