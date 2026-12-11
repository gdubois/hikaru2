#!/usr/bin/env python3
"""Paint-attribution sweep for the mode-2 name-entry bitmap.

DISPCNT at f1015 = 0x1740: MODE 2, so the whole name-entry screen is a 512x160 byte-per-pixel
bitmap in VRAM 0x0-0x7FFF; the engine blits art into it, which is why no BG tile in VRAM matches
ROM verbatim. Attribution therefore has to come from painting ROM windows and reading the
localized pixel diff. This sweeps a ROM range at a fixed granularity.

    gfx_blobpaint.py ROM BASESHOT LO HI [STEP] [VAL] [ROUTE] [SHOT] [FRAMES]

Stays repo-side (pass 42 verdict): the route, shot frames and pixel threshold it bakes are game-2 knowledge.
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image

BASE = np.asarray(Image.open(sys.argv[2]).convert("RGB")).astype(int)
ROM = open(sys.argv[1], "rb").read()
OUT = "work/blobpaint"
os.makedirs(OUT, exist_ok=True)

lo = int(sys.argv[3], 0)
hi = int(sys.argv[4], 0)
step = int(sys.argv[5], 0) if len(sys.argv) > 5 else 0x800
val = int(sys.argv[6], 0) if len(sys.argv) > 6 else 0x11
route = sys.argv[7] if len(sys.argv) > 7 else "tools/routes/name_entry.txt"
shot = int(sys.argv[8], 0) if len(sys.argv) > 8 else 1015
frames = int(sys.argv[9], 0) if len(sys.argv) > 9 else 1030

for off in range(lo, hi, step):
    rb = bytearray(ROM)
    rb[off:off + step] = bytes([val]) * step
    d = f"{OUT}/t"
    os.makedirs(d, exist_ok=True)
    open(f"{d}/t.gba", "wb").write(rb)
    subprocess.run([sys.executable, "-X", "utf8", "tools/mgba_run.py", f"{d}/t.gba",
                    "--frames", str(frames), "--route", route,
                    "--shot", str(shot), "--shot-out", d], capture_output=True)
    png = [f for f in os.listdir(d) if f.endswith(f"_f{shot:06d}.png")]
    if not png:
        print(f"{off:06X} +{step:#x} NO-SHOT", flush=True)
        continue
    px = np.asarray(Image.open(f"{d}/{png[0]}").convert("RGB")).astype(int)
    dd = (px != BASE).any(axis=2)
    n = int(dd.sum())
    if 0 < n < 27000:
        ys, xs = np.nonzero(dd)
        Image.open(f"{d}/{png[0]}").save(f"{OUT}/{off:06X}.png")
        print(f"{off:06X} +{step:#x} {n:6d} px x[{xs.min()},{xs.max()}] y[{ys.min()},{ys.max()}]", flush=True)
    else:
        print(f"{off:06X} +{step:#x} {n}", flush=True)
