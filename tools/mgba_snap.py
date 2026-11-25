#!/usr/bin/env python3
"""Cold-boot mGBA, run a route, snapshot RAM/VRAM/OAM + a shot at MANY frames.

    python3 tools/mgba_snap.py ROM --route R --frames N --at 13850,15400,16700 \
        [--regions wram,iwram,vram,oam,palette] [--out work/gfx/snap]

tools/mgba_run.py can only dump at the end of the run; comparing the SAME screen
state across tabs (where only one word changes) is what locates a string buffer,
so this dumps at every frame in --at from one boot. Files: <out>/f<FRAME>_<region>.bin,
<out>/f<FRAME>.png.
"""
import argparse
import os
import sys

import glob
TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "shared", "tools"))
for _p in glob.glob(os.path.join(TOOLS, "mgba-build", "python", "lib.*")):
    sys.path.insert(0, _p)
import mgba_env  # noqa: F401,E402  (re-execs with mgba-shim.so preloaded; must precede the bindings)
import mgba.image  # noqa: E402
import mgba.core  # noqa: E402
from mgba import log as _log  # noqa: E402

_log.silence()
from mgba_run import KEYS, plan_of  # noqa: E402

REGIONS = {"wram": 0x40000, "iwram": 0x8000, "vram": 0x18000, "oam": 0x400,
           "palette": 0x400}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--route", required=True)
    ap.add_argument("--frames", type=int, required=True)
    ap.add_argument("--at", required=True, help="comma list of frames to snapshot")
    ap.add_argument("--regions", default="wram,iwram,vram,oam,palette")
    ap.add_argument("--out", default="work/gfx/snap")
    a = ap.parse_args()

    core = mgba.core.load_path(a.rom)
    core.reset()
    fb = mgba.image.Image(*core.desired_video_dimensions())
    core.set_video_buffer(fb)
    core.reset()
    os.makedirs(a.out, exist_ok=True)
    regions = [(r, getattr(core.memory, r)) for r in a.regions.split(",")]
    shots = [int(x, 0) for x in a.at.split(",")]
    want = set(shots)
    plan = plan_of(a.route)
    frame = 0

    def snap():
        p = os.path.join(a.out, "f%06d.png" % frame)
        fb.to_pil().convert("RGB").save(p)
        for name, reg in regions:
            n = min(REGIONS.get(name, reg.size), reg.size)
            open(os.path.join(a.out, "f%06d_%s.bin" % (frame, name)), "wb").write(
                bytes(bytearray(reg.u8[0:n])))
        print("snap f=%d -> %s + %s" % (frame, p, ",".join(n for n, _ in regions)), flush=True)

    def step(mask):
        nonlocal frame
        core.set_keys(raw=mask)
        core.run_frame()
        frame += 1
        if frame in want:
            want.discard(frame)
            snap()

    for span, key in plan:
        if frame >= a.frames:
            break
        mask = 0
        for k in key.split("|"):
            if k in KEYS:
                mask |= 1 << getattr(core, KEYS[k])
        for _ in range(min(span, a.frames - frame)):
            step(mask)
        core.set_keys(raw=0)
    while frame < a.frames and want:
        step(0)
    print("ran", frame, "frames")


if __name__ == "__main__":
    main()
