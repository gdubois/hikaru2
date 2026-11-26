#!/usr/bin/env python3
"""gfx_pairscreen.py VRAM.BIN ROM [PAIR,..] - list every HG02+HG05 label pair whose runs
appear verbatim in a dumped frame's VRAM (the pass-19 attribution step: dump with
`mgba_run.py --probe F --dump vramfull:0:131072=v.bin`, then read off which label pairs the
frame actually streams). A pair is `live` per item: blank tiles never match, so live < items
is normal for a bar whose run has empty glyphs."""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools"))
import hg05

rom = open(sys.argv[2], "rb").read()
vram = open(sys.argv[1], "rb").read()
want = {int(x, 0) for x in sys.argv[3:]}
blocks = {}
for off in range(0x10000, 0x18000, 32):
    blk = vram[off:off + 32]
    if blk.strip(b'\0'):
        blocks.setdefault(blk, []).append(off)
for p in (m.start() for m in re.finditer(b'HG\x02\xcd', rom)):
    try:
        labels, runs, rb, do = hg05.parse(rom, p)
    except Exception:
        continue
    hits = []
    for (a1, a0, oa, _), (ro, ln) in zip(labels, runs):
        n = ln // 32
        if n == 0:
            continue
        seq = [rom[do + ro + 32 * k:do + ro + 32 * k + 32] for k in range(n)]
        cands = set(blocks.get(seq[0], []))
        for k in range(1, n):
            cands = {c for c in cands if vram[c + k * 32:c + k * 32 + 32] == seq[k]}
        if cands:
            hits.append((min(cands), n, ln))
    if hits and (not want or p in want):
        lo = min(h[0] for h in hits)
        print(f"{p:#x} items={len(labels)} live={len(hits)}/{len(labels)} VRAM {lo:#x} tiles={sum(h[1] for h in hits)} "
              + ' '.join(f"{h[0]:#x}/{h[2]}" for h in sorted(hits)))
