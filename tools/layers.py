#!/usr/bin/env python3
"""layers.py - layer isolation from ONE frozen frame: replay the route to FRAME,
save a state, then re-render that same frame with each layer group disabled.
An earlier version re-replayed from cold for each variant, and this game's
replays are not bit-identical, so its variants show a different moment.

    LD_PRELOAD=tools/mgba-build/mgba-shim.so python3 tools/layers.py ROM \
        --route tools/routes/freeplay.txt --frame 13400 --out work/qa/hud/lay
"""
import argparse
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mgba_run as R  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("rom")
ap.add_argument("--route", required=True)
ap.add_argument("--frame", type=int, required=True)
ap.add_argument("--out", help="writes OUT_all/noOBJ/objonly/bg0..3.png (PNG) plus "
                "OUT_oam.bin of the frozen frame")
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
oam = bytes(bytearray(core.memory.oam.u8[0:0x400]))
with open(a.out + "_oam.bin", "wb") as h:
    h.write(oam)
fb.to_pil().convert("RGB").save(a.out + "_all.png")


def layers(bg, obj):
    for i in range(4):
        r.disableBG[i] = not bg[i]
    r.disableOBJ = not obj


for tag, bg, obj in (("noOBJ", [True] * 4, False), ("objonly", [False] * 4, True),
                     ("bg0", [True, False, False, False], False),
                     ("bg1", [False, True, False, False], False),
                     ("bg2", [False, False, True, False], False),
                     ("bg3", [False, False, False, True], False)):
    core.load_raw_state(state)
    layers(bg, obj)
    core.set_keys(raw=0)
    core.run_frame()
    fb.to_pil().convert("RGB").save("%s_%s.png" % (a.out, tag))
print("wrote %s_{all,noOBJ,OBJonly,bg0..3}.png + _oam.bin" % a.out, file=sys.stderr)
