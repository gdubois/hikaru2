#!/usr/bin/env python3
"""panel_map.py - decode the side-panel label cells and find their ROM source.

VRAM map base 0x0E000 (32x32 cells, scroll 0) was proved by the block-zero sweep
(tools/panel_cells.py): the map windows that moved the panel sat at
0x0E260-0x0E4A0 = cells (16..31, rows 6..9). This prints the tile indices of the
label cells, the tiles' VRAM bytes, and greps the JP + build ROM for each run.

    LD_PRELOAD=tools/mgba-build/mgba-shim.so python3 tools/panel_map.py \
        ROM STATE.RAW [JP_ROM BUILD_ROM]
"""
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
import mgba_run as R  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

mgba = R.mgba
from mgba import ffi  # noqa: E402

rom, state = sys.argv[1], sys.argv[2]
POOLS = [int(x, 0) for x in sys.argv[3:5]] or None

core = mgba.core.load_path(rom)
fb = mgba.image.Image(*core.desired_video_dimensions())
core.set_video_buffer(fb)
core.reset()
with open(state, "rb") as fh:
    assert core.load_raw_state(fh.read()), "state rejected"
core.set_keys(raw=0)
for _ in range(20):
    core.run_frame()
buf = bytearray(ffi.buffer(core._native.video.vram, 0x20000))
np.array(fb.to_pil().convert("RGB")).tofile("/dev/null")
Image.fromarray(np.array(fb.to_pil().convert("RGB"))).save("work/gfx/p52/sidemap_base.png")

MAP = 0x0E000
W = 32

def cell(col, row):
    at = MAP + 2 * (row * W + col)
    ent = buf[at] | buf[at + 1] << 8
    tidx, pal, flipy, flipx, prio = ent & 0x3FF, ent >> 12 & 3, ent >> 11 & 1, ent >> 10 & 1, ent >> 14 & 1
    return tidx, pal, flipy, flipx, prio


print("cells cols 22-28, rows 8-20 (x=col*8, y=row*8)")
for row in range(8, 21):
    out = []
    for col in range(22, 29):
        t, pal, fy, fx, pr = cell(col, row)
        out.append("%3d.p%d%s%s%s" % (t, pal, "Y" if fy else "", "X" if fx else "", str(pr)))
    print("row %2d y%3d: %s" % (row, row * 8, " ".join(out)))

# distinct tiles used by the label cells
tiles = {}
for row in range(8, 21):
    for col in range(22, 28):
        t, pal, *_ = cell(col, row)
        tiles.setdefault(t, []).append((col, row, pal))
print("\ntiles used:", len(tiles))
jp = open("rom/Hikaru no Go (Japan).gba", "rb").read() if len(sys.argv) > 5 else None
en = open("build/Hikaru no Go (English).gba", "rb").read() if len(sys.argv) > 5 else None

def _all(hay, needle):
    out, i = [], 0
    while True:
        i = hay.find(needle, i)
        if i < 0:
            return out
        out.append(i)
        i += 1


SWEEP = [0x52A0, 0x52E0, 0x5320, 0x5360, 0x53A0, 0x5480, 0x54A0, 0x54C0, 0x54E0,
         0x5500, 0x5520, 0x5540, 0x5560, 0x5580, 0x55A0]
print("\nVRAM bytes at swept label tiles + ROM hits:")
for off in SWEEP:
    b = bytes(buf[off:off + 0x20])
    hits = " jp=%s" % [hex(i) for i in _all(jp, b)] if jp else ""
    hits += " en=%s" % [hex(i) for i in _all(en, b)] if en else ""
    print("%05X %s%s" % (off, b.hex(), hits))
