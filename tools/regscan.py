#!/usr/bin/env python3
"""regscan.py - which register drives which pixels, measured by killing it.

Writes 0 to one display register at a route frame, runs one frame, and reports the
bounding box of the pixels that changed. No bit-map assumptions: if killing BLDCNT
changes only the panel, the blend belongs to the panel; if killing BG2CNT changes the
title strip, that art is BG2.

    LD_PRELOAD=tools/mgba-build/mgba-shim.so python3 tools/regscan.py ROM \
        --route tools/routes/crt_record.txt --frame 9500

Registers are read through core.memory.io.u16, which is a LIVE view at BYTE offsets:
writing 0x0000 to offset 0 blacks the screen, 0x0080 forces the display off (white),
and writing a value back reproduces the frame.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mgba_run as R  # noqa: E402

REGS = [("DISPCNT", 0x00), ("BG0CNT", 0x08), ("BG1CNT", 0x0A), ("BG2CNT", 0x0C),
        ("BG3CNT", 0x0E), ("BG0HOFS", 0x10), ("BG0VOFS", 0x12), ("BG1HOFS", 0x14),
        ("BG1VOFS", 0x16), ("BG2HOFS", 0x18), ("BG2VOFS", 0x1A), ("BG3HOFS", 0x1C),
        ("BG3VOFS", 0x1E), ("WIN0H", 0x40), ("WIN0V", 0x42), ("WININ", 0x44),
        ("MOSAIC", 0x4C), ("BLDCNT", 0x50), ("BLDALPHA", 0x52)]


def shot(fb):
    return fb.to_pil().convert("RGB")


def diff(a, b):
    """-> (changed px count, bbox or None, mean lum of b)."""
    w, h = a.size
    minx, miny, maxx, maxy = w, h, -1, -1
    n = 0
    lum = 0
    pa, pb = a.load(), b.load()
    for y in range(h):
        for x in range(w):
            q = pb[x, y]
            lum += sum(q)
            if pa[x, y] != q:
                n += 1
                if x < minx:
                    minx = x
                if y < miny:
                    miny = y
                if x > maxx:
                    maxx = x
                if y > maxy:
                    maxy = y
    box = None if maxx < 0 else (minx, miny, maxx, maxy)
    return n, box, lum / (w * h * 3)


ap = argparse.ArgumentParser()
ap.add_argument("rom")
ap.add_argument("--route", required=True)
ap.add_argument("--frame", type=int, required=True)
ap.add_argument("--regs", help="comma list of names to probe (default all)")
a = ap.parse_args()

core = R.mgba.core.load_path(a.rom)
fb = R.mgba.image.Image(*core.desired_video_dimensions())
core.set_video_buffer(fb)
core.reset()
frame = 0
for span, keys in R.plan_of(a.route):
    mask = 0
    for k in keys.split("|"):
        if k in R.KEYS:
            mask |= 1 << getattr(core, R.KEYS[k])
    while span and frame < a.frame:
        core.set_keys(raw=mask)
        core.run_frame()
        span, frame = span - 1, frame + 1
    core.set_keys(raw=0)
while frame < a.frame:              # not `while not stop`: the route loop above can land
    core.set_keys(raw=0)            # exactly on a.frame and this would then overshoot it
    core.run_frame()
    frame += 1                      # and never come back, running frames forever

io = core.memory.io.u16
print("f%d" % frame, " ".join("%s=%04X" % (n, io[o]) for n, o in REGS))
keep = {n for n in (a.regs or "").split(",")} - {""}
# Clearing a whole BGCNT only moves priority/mosaic/blank, so the DISPCNT layer-enable
# bits get their own rows - those are what say which layer owns which art (bits 8-11 BG0-3,
# 12 OBJ, 13 windows, 14 OBJ effects, 15 BG3 effects).
EN = [(8, "BG0"), (9, "BG1"), (10, "BG2"), (11, "BG3"), (12, "OBJ"), (13, "WIN"),
      (14, "OBJFX"), (15, "BG3FX")]
disc = io[0x00]
probes = [(n, o, 0) for n, o in REGS]
probes += [("DISPCNT!" + nm, 0x00, disc & ~(1 << bit)) for bit, nm in EN if disc >> bit & 1]
for name, off, val in probes:
    if keep and not any(k in name for k in keep):
        continue
    orig = io[off]
    io[off] = val
    core.set_keys(raw=0)
    core.run_frame()
    killed = shot(fb)
    io[off] = orig
    core.set_keys(raw=0)
    core.run_frame()
    n, box, lum = diff(killed, shot(fb))      # killed vs one frame later, restored
    print("%-11s %04X -> %04X  px %5d box %s lum %6.1f"
          % (name, orig, val, n, box, lum))
