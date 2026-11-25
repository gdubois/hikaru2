#!/usr/bin/env python3
"""panel_win.py - which VRAM window paints the in-match side panel?

Warps a raw state, then zeroes one big VRAM window at a time (state reloaded
before each poke) and reports the changed-pixel bbox.

    LD_PRELOAD=tools/mgba-build/mgba-shim.so python3 tools/panel_win.py \
        "rom/Hikaru no Go (Japan).gba" save_states/freeplay_side.raw.ss0 [STEP LO HI]
"""
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
import mgba_run as R  # noqa: E402  (installs the repo's mgba binding path)
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

mgba = R.mgba
from mgba import ffi  # noqa: E402

rom, state = sys.argv[1], sys.argv[2]
LO, HI, STEP = 0x0, 0x20000, 0x4000
if len(sys.argv) > 3:
    STEP, LO, HI = (int(x, 0) for x in sys.argv[3:6])
BOX = (185, 70, 240, 160)

core = mgba.core.load_path(rom)
fb = mgba.image.Image(*core.desired_video_dimensions())
core.set_video_buffer(fb)
core.reset()
with open(state, "rb") as fh:
    assert core.load_raw_state(fh.read()), "state rejected"
buf = ffi.buffer(core._native.video.vram, 0x20000)
VRAM0 = bytearray(buf[:])


def render(n=2):
    core.set_keys(raw=0)
    for _ in range(n):
        core.run_frame()
    return np.array(fb.to_pil().convert("RGB"))


base = render(20)
Image.fromarray(base).save("work/gfx/p52/sidewin_base.png")
st = core.save_raw_state()
for lo in range(LO, HI, STEP):
    hi = min(lo + STEP, HI)
    core.load_raw_state(st)
    buf[lo:hi] = b"\0" * (hi - lo)
    px = render(2)
    d = np.any(px != base, axis=2)
    ys, xs = np.nonzero(d)
    inside = int(d[BOX[1]:BOX[3], BOX[0]:BOX[2]].sum())
    if len(xs):
        print("0x%05X-0x%05X px %5d box (%d,%d)-(%d,%d) in-panel %d"
              % (lo, hi, len(xs), xs.min(), ys.min(), xs.max(), ys.max(), inside), flush=True)
    else:
        print("0x%05X-0x%05X px 0" % (lo, hi), flush=True)
