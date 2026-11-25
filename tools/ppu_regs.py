#!/usr/bin/env python3
"""ppu_regs.py - real PPU register snapshot at a route frame.

`core.memory.io.u16` is a LIVE view indexed by BYTE offset: writing 0x0000 to offset 0
blacks the frame, 0x0080 forces the display off (white), and writing back what was read
reproduces the frame. So the labels below are byte offsets and the values are the ones
mGBA holds at that frame. DISPCNT bits (GBATEK): 0-1 mode, 3 Hblank IRQ, 4 Vblank IRQ,
5 OBJ 1D mapping, 7 force display off, 8-11 BG0-BG3 enable, 12 OBJ, 13 text windows,
14 OBJ effects (mosaic/blend, OBJ window), 15 BG3 effects (modes 5/6: BG2 16bpp). To attribute
pixels to a register instead of decoding it, use `tools/regscan.py`.

    python3 tools/ppu_regs.py ROM --route tools/routes/room_hub.txt --frame 7000
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mgba_run as R  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("rom")
ap.add_argument("--route", required=True)
ap.add_argument("--frame", type=int, required=True)
a = ap.parse_args()

NAMES = {0x00: "DISPCNT", 0x08: "BG0CNT", 0x0A: "BG1CNT", 0x0C: "BG2CNT", 0x0E: "BG3CNT",
         0x10: "BG0HOFS", 0x12: "BG0VOFS", 0x14: "BG1HOFS", 0x16: "BG1VOFS",
         0x18: "BG2HOFS", 0x1A: "BG2VOFS", 0x1C: "BG3HOFS", 0x1E: "BG3VOFS",
         0x40: "WIN0H", 0x42: "WIN0V", 0x44: "WININ", 0x4C: "MOSAIC",
         0x50: "BLDCNT", 0x52: "BLDALPHA"}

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
while frame < a.frame:
    core.set_keys(raw=0)
    core.run_frame()
    frame += 1

io16 = core.memory.io.u16


def u16(off):                      # mgba indexes io.u16 by byte offset
    return io16[off]
for off, name in sorted(NAMES.items()):
    v = u16(off)
    extra = ""
    if name.endswith("CNT") and off != 0:
        extra = (" chars=0x%04X screen=0x%04X %s prio=%d mosaic=%d blank=%d"
                 % ((v >> 2 & 3) * 0x2000, (v >> 8 & 3) * 0x800,
                    "16bpp" if v & 0x20 else "4bpp", v & 3, (v >> 12) & 1, (v >> 13) & 1))
    print("%-8s %04X%s" % (name, v, extra))
d = u16(0)
print("DISPCNT bits: mode=%d BG0=%d BG1=%d BG2=%d BG3=%d OBJ=%d WIN=%d OBJFX=%d BG3FX=%d "
      "OBJ1D=%d blank=%d irq(h/v)=%d%d"
      % (d & 3, *(d >> s & 1 for s in (8, 9, 10, 11, 12, 13, 14, 15, 5, 7, 3, 4))))
