#!/usr/bin/env python3
"""panel_cells.py - VRAM tile/map blocks that paint the side-panel LABEL column.

Warps a raw state; for each 32-byte window in the ranges given, zeroes it, renders
one frame, and reports (with its bytes) every window that moves a pixel inside the
label boxes. That names the runtime tiles behind アゲハマ / モクスウ without any
PPU register decode.

    LD_PRELOAD=tools/mgba-build/mgba-shim.so python3 tools/panel_cells.py \
        ROM STATE.RAW 0x4000:0x8000 [0xC000:0x10000 ...]
"""
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
import mgba_run as R  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

mgba = R.mgba
from mgba import ffi  # noqa: E402

rom, state = sys.argv[1], sys.argv[2]
RANGES = [tuple(int(x, 0) for x in r.split(":")) for r in sys.argv[3:]] or [(0x4000, 0x8000)]
# label boxes measured off the warped-state shot: the four kana rows
# (y79-85, y95-101, y125-130, y140-146), x185-216
BOXES = [(185, 78, 217, 86), (185, 94, 217, 102), (185, 124, 217, 131), (185, 139, 217, 147)]

core = mgba.core.load_path(rom)
fb = mgba.image.Image(*core.desired_video_dimensions())
core.set_video_buffer(fb)
core.reset()
with open(state, "rb") as fh:
    assert core.load_raw_state(fh.read()), "state rejected"
buf = ffi.buffer(core._native.video.vram, 0x20000)


def render(n):
    core.set_keys(raw=0)
    for _ in range(n):
        core.run_frame()
    return np.array(fb.to_pil().convert("RGB"))


base = render(20)
Image.fromarray(base).save("work/gfx/p52/sidecells_base.png")
hitmask = np.zeros(base.shape[:2], bool)
for x0, y0, x1, y1 in BOXES:
    hitmask[y0:y1, x0:x1] = True
st = core.save_raw_state()
hits = []
for lo, hi in RANGES:
    for off in range(lo, hi, 0x20):
        core.load_raw_state(st)
        buf[off:off + 0x20] = b"\0" * 0x20
        px = render(2)
        d = np.any(px != base, axis=2)
        inn = int((d & hitmask).sum())
        if not inn:
            continue
        ys, xs = np.nonzero(d)
        hits.append((off, inn, len(xs), xs.min(), ys.min(), xs.max(), ys.max()))
        print("%05X in %4d px %6d box (%d,%d)-(%d,%d) %s"
              % (off, inn, len(xs), xs.min(), ys.min(), xs.max(), ys.max(),
                 buf[off:off + 0x20].hex()), flush=True)
print("hits:", len(hits))
