#!/usr/bin/env python3
"""poke.py - one-frame runtime pokes on a frozen frame: replay the route to FRAME,
then re-render FRAME+1 from the same state with a display-register tweak, to see who wins
the label's priority contest against the panel plate.

    LD_PRELOAD=tools/mgba-build/mgba-shim.so python3 tools/poke.py ROM \
        --route tools/routes/freeplay.txt --frame 13400 --out work/qa/hud/poke
"""
import argparse
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mgba_run as R  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("rom")
ap.add_argument("--route", required=True)
ap.add_argument("--frame", type=int, required=True)
ap.add_argument("--out")
a = ap.parse_args()

core = R.mgba.core.load_path(a.rom)
fb = R.mgba.image.Image(*core.desired_video_dimensions())
core.set_video_buffer(fb)
core.reset()
r = core._native.video.renderer

f = 0
for span, ks in R.plan_of(a.route):
    m = 0
    for k in ks.split("|"):
        if k in R.KEYS:
            m |= 1 << getattr(core, R.KEYS[k])
    while span and f < a.frame:
        core.set_keys(raw=m)
        core.run_frame()
        f, span = f + 1, span - 1
    core.set_keys(raw=0)
    if f >= a.frame:
        break
while f < a.frame:
    core.set_keys(raw=0)
    core.run_frame()
    f += 1

state = core.save_raw_state()
io = core.memory.io.u16
print("pre-poke: DISPCNT=%04X BG0CNT=%04X BG1CNT=%04X BG2CNT=%04X"
      % (io[0x00], io[0x08], io[0x0A], io[0x0C]), file=sys.stderr)


def shot(tag):
    fb.to_pil().convert("RGB").save("%s_%s.png" % (a.out, tag))


def variant(tag, bg=(True, True, True, True), obj=True, poke=None):
    core.load_raw_state(state)
    for i in range(4):
        r.disableBG[i] = not bg[i]
    r.disableOBJ = not obj
    if poke:
        poke()
    core.set_keys(raw=0)
    core.run_frame()
    shot(tag)


variant("base")
# shortcut: io.u16 writes do not stick (post-poke readback is unchanged), so this variant is a
# no-op - disable the layer through the renderer instead (layers.py --disable-bg).
variant("bg1prio1", poke=lambda: io.__setitem__(0x0A, 0x1D81))
variant("noBG1", bg=(True, False, True, True))
print("post-poke readback BG1CNT=%04X" % io[0x0A], file=sys.stderr)

BAND = range(193, 240)
ROWS = (71, 73, 75, 77)


def band(tag):
    from PIL import Image
    im = Image.open("%s_%s.png" % (a.out, tag)).convert("RGB")
    for y in ROWS:
        print("%-9s y%d %s" % (tag, y, " ".join(
            "%03d" % round(0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2])
            for p in [im.getpixel((x, y)) for x in BAND])))


for tag in ("base", "bg1prio1", "noBG1"):
    band(tag)
