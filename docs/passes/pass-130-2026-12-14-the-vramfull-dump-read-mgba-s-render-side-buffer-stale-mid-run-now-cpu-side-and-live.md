## Pass 130 (2026-12-14): the vramfull dump read mGBA's render-side buffer - stale mid-run, now CPU-side and live

## What happened
Pass 129's probes reported `tools/mgba_run.py --dump vramfull` as a "static snapshot"
(byte-identical at f1300/f1350/f1400 in one run) and voided every VRAM-side probe,
including the pass-126b carrier verification. Coordinator verification split that
claim in two:

1. **The reader was wrong, mid-run.** `region_bytes("vramfull")` read
   `core._native.video.vram` - mGBA's render-side image. That buffer is stale between
   frames (synced only at run end): end-of-run dumps are live (f1200 vs f1400 end
   dumps differ at 198 byte positions, f1168 vs f1400 at 298; artifacts
   `work/qa/vd_{a,c,d}.bin`), mid-run ones are not. The CPU-side `core.memory.vram`
   region (0x18000) equals the native image's real head byte-for-byte
   (`work/qa/vr_cpu.bin` == `vr_e.bin[:0x18000]`) and is live at every frame
   (f1200 vs f1400 mid-run dumps differ, first diff 0xC0CB; `work/qa/vl_{a,b}.bin`).
   The native tail (0x18000-0x20000) is not real VRAM: zero in one run, garbage in
   the next.
2. **The probe window was also static.** 1300-1400 on `name_entry_type.txt` is idle
   post-typing: VRAM genuinely does not change there (f1300 vs f1400 `vram` dumps
   identical, `work/qa/vl_{c,d}.bin`). Probes inside that window were void for a
   second reason, tool or not. Straddling frames (1200 vs 1400) always differ.

## Change (tool + docs + test, no ROM/text/stage change)
- `region_bytes("vramfull")` now returns the CPU-side 0x18000 region zero-padded to
  0x20000: live at every frame, deterministic tail, same offsets for every consumer
  (the BG/OBJ maps sit at their standard GBA offsets inside 0x18000).
- `--find` scanned the same stale native buffer; it now scans the live CPU-side
  region per frame.
- Wrong claims corrected: the docstring/help "BG maps at 0x1C000+/0x18000+" and
  `tools/README.md`'s "`vram` misses the BG screen maps" were false against the
  measured image (maps at 0xC000+, inside 0x18000; `vram` carries them).
- `tests/test_mgba_vramdump.py`: one run, mid-run `vramfull` at f1200 and f1400 must
  differ, with the diff inside tiles/maps. 1300-1400 would pass even on a broken
  reader, so the test straddles the typing window explicitly.

## Record corrections
Pass 129's entry and the `docs/re/name-entry-doubling.md` §9 addendum keep their
original text and gain a CORRECTED note (repo convention, cf. pass 117): the
"static snapshot / every VRAM-side probe void" claim stands only for mid-run probes
made before this fix; end-of-run probes were always live, and the 1300-1400 window
is static VRAM regardless. The pass-126b "carrier absent at VRAM 0xC000 at f1400"
result stays inconclusive-as-stated; post-fix re-runs are now possible.

## Verification
- `tests/test_mgba_vramdump.py` green; full `tools/check.py` green.
- Artifacts: `work/qa/vd_{a,c,d}.bin` (end-of-run), `vr_{e,cpu}.bin` (equivalence),
  `vl_{a,b,c,d}.bin` (mid-run liveness + static window).
- Pitch rows (7321028, 225542) stay unshipped per the pass-129 ruling; the
  narrow-art RE resumes on the live reader.

## CORRECTED (pass 132): the window base is VRAM 0x400, not 0x0
NarrowArt's addendum 3 measured the shim's `vram` window: base VRAM 0x06000400 -
the 0x400 palette is a separate region and is NOT inside the `vramfull` dump, so
dump index i is VRAM 0x400+i and the window covers VRAM 0x400-0x18400. Every
offset label this entry (and the first mgba_run docstring / README line) attached
to dump indices is therefore shifted -0x400 relative to true VRAM: the "first diff
0xC0CB" of the liveness check is VRAM 0xC4CB, and "BG/OBJ maps at their standard
GBA offsets inside 0x18000" holds only relative to that base (map 0xC000 = dump
index 0xBC00). The reader itself was correct from the start - same window, live,
byte-equal to the native head - only the index-to-VRAM mapping in prose was wrong.
Docstring, README line and this entry corrected in pass 132; tests and liveness
verdicts are base-independent and stand.
