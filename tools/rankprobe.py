#!/usr/bin/env python3
"""rankprobe.py - count the rank stars on the 個別データ profile screen for a given save.

The profile panel draws one OBJ star per rank step in a fixed band, so the star count is a
machine-readable rank oracle: no OCR, no eyeballing the sheet.

  LD_PRELOAD=$PWD/tools/mgba-build/mgba-shim.so python3 tools/rankprobe.py \
      work/gfx/p54/scratch.gba --route tools/routes/rank_probe.txt \
      --sav work/gfx/p54/x.sav [--set ADDR:VAL ...] [--frame 11300] [--shot OUT.png]

--set patches SRAM before the run with the same rules as tools/mgba_sav.py (block checksums
recomputed), so a hand-seeded stats block survives the loader. --frame is the shot frame
(route defaults land on the profile panel at ~f11300); --shot writes the PNG for eyeballing.
Prints `stars=N` plus one line per blob (`star x=a-b y=c-d`).

Worked example, stays by design (ruling 10): the fixed star band and the f11300 panel frame
are game 1's rank-banner shape, so this is method for game 2, not a shared tool.
"""
import argparse
import glob
import hashlib
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
for _p in glob.glob(os.path.join(TOOLS, "mgba-build", "python", "lib.*")):
    sys.path.insert(0, _p)

sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "shared", "tools"))
import mgba_env  # noqa: F401,E402  (re-execs with mgba-shim.so preloaded; must precede the bindings)
import mgba.core  # noqa: E402
import mgba.image  # noqa: E402
from mgba import log as _log  # noqa: E402

from mgba_run import KEYS, plan_of  # noqa: E402
from mgba_sav import recompute_checksums  # noqa: E402

# the rank-star band on the profile panel: y 33-56 of the 240x160 shot, star yellow
BAND = (33, 56)


def is_star_yellow(rgb):
    r, g, b = rgb
    return r > 200 and g > 180 and b < 120


def count_stars(img):
    """-> list of (x0, x1, y0, y1) yellow star blobs in the rank band, left to right."""
    px = img.load()
    w, h = img.size
    cols = {}
    for y in range(BAND[0], min(BAND[1], h)):
        for x in range(w):
            if is_star_yellow(px[x, y]):
                cols.setdefault(x, []).append(y)
    blobs = []
    for x in sorted(cols):
        ys = cols[x]
        if blobs and x - blobs[-1][1] <= 2:
            blobs[-1][1] = x
            blobs[-1][2] = min(blobs[-1][2], min(ys))
            blobs[-1][3] = max(blobs[-1][3], max(ys))
        else:
            blobs.append([x, x, min(ys), max(ys)])
    return [tuple(b) for b in blobs if b[1] - b[0] >= 5]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--route", required=True)
    ap.add_argument("--sav")
    ap.add_argument("--set", action="append", default=[], metavar="ADDR:VAL")
    ap.add_argument("-w", "--width", type=int, default=2, choices=(1, 2, 4))
    ap.add_argument("--frame", type=int, default=11300)
    ap.add_argument("--shot", help="write the profile shot here")
    ap.add_argument("--save-out", help="write the run's final SRAM here (never a real save)")
    a = ap.parse_args()

    core = mgba.core.load_path(a.rom)
    if core is None:
        raise SystemExit(f"mGBA could not load {a.rom}")
    core.reset()
    sram = core.memory.sram
    buf = bytearray(open(a.sav, "rb").read()) if a.sav else bytearray(0x7FFF)
    for spec in a.set:
        off, val = spec.rsplit(":", 1)
        off, val = int(off, 0), int(val, 0)
        buf[off:off + a.width] = val.to_bytes(a.width, "little")
    if a.set:
        recompute_checksums(buf)
    for i, b in enumerate(buf):
        sram.u8[i] = b

    fb = mgba.image.Image(*core.desired_video_dimensions())
    core.set_video_buffer(fb)
    core.reset()
    frame = 0
    for span, keys in plan_of(a.route):
        mask = 0
        for k in keys.split("|"):
            if k in KEYS:
                mask |= 1 << getattr(core, KEYS[k])
        for _ in range(span):
            core.set_keys(raw=mask)
            core.run_frame()
            frame += 1
            if frame == a.frame:
                img = fb.to_pil().convert("RGB")
                if a.shot:
                    os.makedirs(os.path.dirname(a.shot) or ".", exist_ok=True)
                    img.save(a.shot)
                blobs = count_stars(img)
                for b in blobs:
                    print("star x=%d-%d y=%d-%d" % b)
                print("stars=%d f=%d shot=%s" % (
                    len(blobs), frame, hashlib.md5(img.tobytes()).hexdigest()[:12]))
                break
        core.set_keys(raw=0)
        if frame >= a.frame:
            break
    if frame < a.frame:
        raise SystemExit(f"route ended at f={frame} before --frame {a.frame}")
    if a.save_out:
        os.makedirs(os.path.dirname(a.save_out) or ".", exist_ok=True)
        open(a.save_out, "wb").write(bytes(bytearray(sram.u8[0:])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
