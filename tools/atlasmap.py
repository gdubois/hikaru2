#!/usr/bin/env python3
"""atlasmap.py - locate tile-drawn chrome tiles on screen by binary zeroing.

For a ROM window of 32-byte tile blocks, run K = ceil(log2(nblocks)) cold-boot
probes (mesen_qa route/shots) that zero only the blocks whose index has bit k
set. A screen pixel that vanishes in exactly the probes {k...} is drawn from
the tile block with index sum(1<<k) - so one sweep maps every visible tile in
the window to its screen rectangle, no tilemap decoding needed.

  python3 tools/atlasmap.py LO HI [--shot 5300] [--name am] [--png]

Tiles shared by several places (deduplicated atlases) show several rectangles
under one index; ambiguous pixels are reported as index -1.
"""
import argparse, os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesen_qa import QA, ROOT, LABELS, base_shot, emu_run, BUILD

import math


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lo"); ap.add_argument("hi")
    ap.add_argument("--shot", type=int, default=5300)
    ap.add_argument("--name", default="am")
    ap.add_argument("--rom", default=BUILD)
    ap.add_argument("--png", action="store_true")
    ap.add_argument("--tsv", help="write idx rom x0 y0 x1 y1 rows here")
    a = ap.parse_args()
    lo, hi = int(a.lo, 0), int(a.hi, 0)
    n = (hi - lo) // 32
    bits = math.ceil(math.log2(n)) if n > 1 else 1
    rom = bytearray(open(a.rom, "rb").read())
    d = os.path.join(QA, a.name)
    os.makedirs(d, exist_ok=True)
    base = np.array(Image.open(base_shot(a.shot)).convert("RGB"))
    diffs = []
    for k in range(bits):
        rom = bytearray(open(a.rom, "rb").read())
        scratch = os.path.join(ROOT, "work", "p6am-%s-b%d.gba" % (a.name, k))
        for j in range(n):
            if (j >> k) & 1:
                rom[lo + j * 32: lo + (j + 1) * 32] = bytes(32)
        open(scratch, "wb").write(rom)
        got = emu_run(scratch, os.path.join(d, "b%d" % k), a.shot)
        new = np.array(Image.open(got).convert("RGB"))
        diffs.append(np.any(base != new, axis=2))
        print("bit %d: %d changed px" % (k, int(diffs[-1].sum())), flush=True)
    # per-pixel block index
    H, W = diffs[0].shape
    idx = np.full((H, W), 0, np.int32)
    anyc = np.zeros((H, W), bool)
    for k, dm in enumerate(diffs):
        idx += dm.astype(np.int32) << k
        anyc |= dm
    # consistency: an attributed pixel must also vanish when all bits are set
    # (probe with every block zeroed is implied by the AND of all bits)
    rects = {}
    for y, x in zip(*np.nonzero(anyc)):
        i = int(idx[y, x])
        if i >= n:
            i = -1  # impossible index -> ambiguous/shared
        r = rects.setdefault(i, [x, y, x, y])
        r[0] = min(r[0], x); r[1] = min(r[1], y)
        r[2] = max(r[2], x); r[3] = max(r[3], y)
    for i in sorted(rects):
        x0, y0, x1, y1 = rects[i]
        tag = ""
        if i >= 0:
            tag = " rom %06X" % (lo + i * 32)
        print("  idx %4s%s  box x%d y%d %dx%d" % (i, tag, x0, y0, x1 - x0 + 1, y1 - y0 + 1))
    if a.tsv:
        with open(a.tsv, "w") as f:
            for i in sorted(rects):
                f.write("%d\t%s\t%d\t%d\t%d\t%d\n"
                        % (i, "%06X" % (lo + i * 32) if i >= 0 else "-", *rects[i]))
        print("wrote", a.tsv)
    for nm, x, y, w, h in LABELS:
        got = [(i, rects[i]) for i in rects if rects[i][0] >= x and rects[i][1] >= y
               and rects[i][2] < x + w and rects[i][3] < y + h]
        print("%s label tiles: %d" % (nm, len(got)))
        for i, (x0, y0, x1, y1) in sorted(got):
            print("   %s %06X x%d y%d" % (i, lo + i * 32 if i >= 0 else 0, x0, y0))
    if a.png:
        vis = np.array(Image.open(base_shot(a.shot)).convert("RGB"))
        import colorsys
        out = vis.copy()
        for i, (x0, y0, x1, y1) in rects.items():
            r, g, b = [int(c * 255) for c in colorsys.hsv_to_rgb(((i % 17) / 17.0), .9, 1.)]
            for x in range(x0, x1 + 1):
                out[y0, x] = (r, g, b); out[y1, x] = (r, g, b)
            for y in range(y0, y1 + 1):
                out[y, x0] = (r, g, b); out[y, x1] = (r, g, b)
        Image.fromarray(out).resize((W * 2, H * 2), Image.NEAREST).save(os.path.join(d, "map.png"))
        print("wrote", os.path.join(d, "map.png"))


if __name__ == "__main__":
    main()
