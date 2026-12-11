#!/usr/bin/env python3
"""vramcells.py - screen rect of every VRAM tile block, from ONE frozen frame.

Replay a route to FRAME, save a state, then for each 32-byte VRAM block in
RANGE: zero it in the live buffer, re-render, and report the changed-pixel box.
This is the tile->screen map without any PPU register decode - mGBA's IO reads
through core.memory.u16 return stale values here (this game reconfigures the PPU
mid-frame), so register-based tilemap decoding lies.

    LD_PRELOAD=tools/mgba-build/mgba-shim.so python3 tools/vramcells.py ROM \
        --route tools/routes/multiplayer.txt --frame 7970 --range 0x7000:0xC000 \
        [--poke 800:0x0202A9A8:6] [--out work/gfx/p31/cells.tsv]

--poke uses the shared FRAME:ADDR:VAL grammar (mgba_env); screens behind the
name-entry warp (options, menu, ...) need it or the replay lands on name entry.

One line per block that paints anything: "<vram_off> <px> x<x> y<y> <w>x<h>".
Blocks shared by several places report the union box; a 32-byte block is the
upper or lower half of a 4bpp 8x8 tile (8x4 px of ink).
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mgba_run as R  # noqa: E402
from mgba import ffi  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("rom")
ap.add_argument("--route", required=True)
ap.add_argument("--frame", type=int, required=True)
ap.add_argument("--out", help="write the lines here instead of stdout")
ap.add_argument("--frames", type=int, default=1,
                help="frames to render after each poke (mGBA's tile cache needs "
                     "more than one to notice a direct VRAM write)")
ap.add_argument("--range", default="0x0:0x18000")
ap.add_argument("--poke", action="append", default=[],
                help="FRAME:ADDR:VAL u32 write during replay (shared grammar)")
a = ap.parse_args()
lo, hi = (int(x, 0) for x in a.range.split(":"))
pokes = {}
for fr, addr, val, w in R.parse_pokes(a.poke):
    pokes.setdefault(fr, []).append((addr, val, w))

core = R.mgba.core.load_path(a.rom)
fb0 = R.mgba.image.Image(*core.desired_video_dimensions())
core.set_video_buffer(fb0)
core.reset()
frame, stop = 0, False
for span, keys in R.plan_of(a.route):
    mask = 0
    for k in keys.split("|"):
        if k in R.KEYS:
            mask |= 1 << getattr(core, R.KEYS[k])
    while span and not stop:
        core.set_keys(raw=mask)
        core.run_frame()
        frame += 1
        for addr, val, w in pokes.get(frame, ()):
            R.poke(core, addr, val, w)
        if frame == a.frame:
            stop = True
            break
    span -= 1
    core.set_keys(raw=0)
while not stop:
    core.set_keys(raw=0)
    core.run_frame()
    frame += 1
    for addr, val, w in pokes.get(frame, ()):
        R.poke(core, addr, val, w)
    stop = frame == a.frame

state = core.save_raw_state()
buf = ffi.buffer(core._native.video.vram, 0x18000)
W, H = core.desired_video_dimensions()


def render(n):
    core.load_raw_state(state)
    fb = R.mgba.image.Image(W, H)
    core.set_video_buffer(fb)
    core.set_keys(raw=0)
    for _ in range(n):
        core.run_frame()
    return fb.to_pil().convert("RGB").load()


ctrl = render(a.frames)          # animation baseline: diff against this, not the poke frame
out = open(a.out, "w") if a.out else sys.stdout
for off in range(lo, hi, 32):
    core.load_raw_state(state)
    buf[off:off + 32] = b"\0" * 32
    px = render(a.frames)
    x0, y0, x1, y1 = W, H, -1, -1
    nz = 0
    for y in range(H):
        for x in range(W):
            if px[x, y] != ctrl[x, y]:
                nz += 1
                x0, y0 = min(x0, x), min(y0, y)
                x1, y1 = max(x1, x), max(y1, y)
    if nz:
        print("%05X %d %d %d %d %d" % (off, nz, x0, y0, x1 - x0 + 1, y1 - y0 + 1),
              file=out, flush=True)
if a.out:
    out.close()
    print("wrote", a.out, file=sys.stderr)
