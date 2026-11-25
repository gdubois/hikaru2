#!/usr/bin/env python3
"""vrambox.py - full inventory of the side-panel label tiles: VRAM block -> ROM copies.

Warps a raw state; for each 32-byte VRAM window in the ranges, zeroes it, renders,
and reports every window that moves a pixel inside the label boxes, with the ROM
offsets that hold those exact bytes (verbatim copies) and a nibble histogram.

    LD_PRELOAD=tools/mgba-build/mgba-shim.so python3 tools/vrambox.py \
        ROM STATE.RAW [0x4000:0x8000 ...]
"""
import sys
from collections import Counter

sys.path.insert(0, __file__.rsplit("/", 1)[0])
import mgba_run as R  # noqa: E402
import numpy as np  # noqa: E402

mgba = R.mgba
from mgba import ffi  # noqa: E402

rom, state = sys.argv[1], sys.argv[2]
RANGES = [tuple(int(x, 0) for x in r.split(":")) for r in sys.argv[3:]] or [(0x4000, 0x8000)]
# label bands: card 1 rows y72-88 / y92-108, card 2 rows y124-136 / y136-152, x180-224
BOXES = [(180, 72, 224, 90), (180, 92, 224, 110), (180, 120, 224, 138), (180, 138, 224, 156)]
JP = open("rom/Hikaru no Go (Japan).gba", "rb").read()
EN = open("build/Hikaru no Go (English).gba", "rb").read()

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
hitmask = np.zeros(base.shape[:2], bool)
for x0, y0, x1, y1 in BOXES:
    hitmask[y0:y1, x0:x1] = True
st = core.save_raw_state()
for lo, hi in RANGES:
    for off in range(lo, hi, 0x20):
        core.load_raw_state(st)
        b = bytes(buf[off:off + 0x20])
        buf[off:off + 0x20] = b"\0" * 0x20
        px = render(2)
        d = np.any(px != base, axis=2)
        if not (d & hitmask).any():
            continue
        ys, xs = np.nonzero(d)
        hits, i = [], 0
        while True:
            i = JP.find(b, i)
            if i < 0:
                break
            hits.append(i)
            i += 1
        ident = all(EN[h:h + 0x20] == b for h in hits)
        nib = Counter()
        for by in b:
            nib[by & 15] += 1
            nib[by >> 4] += 1
        print("%05X px %5d box (%d,%d)-(%d,%d) rom %s jp==en %s hist %s"
              % (off, len(xs), xs.min(), ys.min(), xs.max(), ys.max(),
                 " ".join("%06X" % h for h in hits), ident,
                 " ".join("%d:%d" % (k, nib.get(k, 0)) for k in range(16))), flush=True)
