#!/usr/bin/env python3
"""patchdiff.py - cold-boot A/B of hand-written ROM patches: what reaches the screen.

`mgba_sweep.py` walks a contiguous range of equal-size fill windows and prints counts;
this takes a few *named* patches of any length and prints the changed-pixel mask, which is
what identifies the layer a window feeds - a solid plate bar and a 4-px glyph strip both
look like "500 px changed" in a bbox count.

  LD_PRELOAD=$PWD/tools/mgba-build/mgba-shim.so python3 -X utf8 tools/patchdiff.py ROM \
      --route tools/routes/freeplay_side.txt --shot 14000 [--crop 176,60,64,100] [--mask] \
      [--out work/gfx/p52/diff] --patch NAME=LO:LEN[:VAL][,LO:LEN[:VAL]] ...
      [--out work/gfx/p52/diff] --patch NAME=@patches/gfx_rankrec_panel.tsv ...

Each patch goes on a scratch copy under --out; the source ROM and build/ are never written.
Exit 0 even when nothing changed - a null result is the answer half the time.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mgba_run import Session, plan_of  # noqa: E402
from PIL import Image  # noqa: E402
import numpy as np  # noqa: E402


def parse_patch(spec):
    """NAME=LO:LEN[:VAL][,LO:LEN[:VAL]] - one named test may fill several ranges.
    NAME=@STAGE.TSV - every hex row of a build stage, payload and all."""
    name, _, body = spec.partition("=")
    if body.startswith("@"):
        return name, [(int(f[0]), len(bytes.fromhex(f[2])), bytes.fromhex(f[2]))
                      for ln in open(body[1:], encoding="utf-8")
                      for f in [ln.rstrip("\n").split("\t")]
                      if f[0].strip() and not f[0].startswith("#")]
    out = []
    for part in body.split(","):
        f = part.split(":")
        lo, ln = int(f[0], 0), int(f[1], 0)
        out.append((lo, ln, int(f[2], 0) if len(f) > 2 else 0))
    return name, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--route", required=True)
    ap.add_argument("--shot", type=int)
    ap.add_argument("--patch", action="append", default=[], dest="patches")
    ap.add_argument("--crop", help="x,y,w,h applied to saved shots")
    ap.add_argument("--mask", action="store_true", help="print the changed-pixel mask")
    ap.add_argument("--out", default="work/gfx/p52/patchdiff")
    a = ap.parse_args()

    base_rom = open(a.rom, "rb").read()
    plan = plan_of(a.route)
    shot_at = a.shot or max(f for f, _ in plan)
    os.makedirs(a.out, exist_ok=True)
    scratch = os.path.join(a.out, "_patchdiff_tmp.gba")

    def shot(ranges):
        buf = bytearray(base_rom)
        for lo, ln, val in ranges:
            buf[lo:lo + ln] = bytes([val]) * ln if isinstance(val, int) else val
        open(scratch, "wb").write(buf)
        return np.asarray(next(Session(scratch, plan).run([shot_at])).image)

    base = shot([])
    Image.fromarray(base).save(os.path.join(a.out, "_base.png"))
    for spec in a.patches:
        name, ranges = parse_patch(spec)
        px = shot(ranges)
        diff = np.any(px != base, axis=2)
        ys, xs = np.nonzero(diff)
        span = " ".join(f"{lo:#09x}+{ln:#x}" for lo, ln, _ in ranges)
        if len(xs) == 0:
            print(f"{name:<18} {span}: 0 px", flush=True)
            continue
        print(f"{name:<18} {span}: {int(diff.sum())} px  "
              f"bbox ({xs.min()},{ys.min()})-({xs.max()+1},{ys.max()+1})", flush=True)
        if a.mask:
            for y in range(ys.min(), ys.max() + 1):
                print("    " + "".join(
                    "#" if diff[y, x] else "."
                    for x in range(xs.min(), xs.max() + 1)))
        if a.crop:
            x, y, w, h = (int(v) for v in a.crop.split(","))
            px = px[y:y + h, x:x + w]
        Image.fromarray(px).save(os.path.join(a.out, f"{name}.png"))
    os.remove(scratch)


if __name__ == "__main__":
    main()
