#!/usr/bin/env python3
"""Render a range of 16bpp (RGB555) GBA tile art - BG text surfaces use this format.

 python3 tools/rgb555.py ROM --off 0x37EC00 --len 0x400 [--tw 8 --th 8 --cols 8 --scale 6]
"""
import argparse

import numpy as np
from PIL import Image, ImageDraw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("--off", type=lambda v: int(v, 0), default=0)
    ap.add_argument("--len", type=lambda v: int(v, 0), default=0)
    ap.add_argument("--tw", type=int, default=8)
    ap.add_argument("--th", type=int, default=8)
    ap.add_argument("--cols", type=int, default=8)
    ap.add_argument("--scale", type=int, default=6)
    ap.add_argument("--grid", action="store_true")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    data = open(a.src, "rb").read()
    d = data[a.off:a.off + (a.len or len(data) - a.off)]
    tsz = a.tw * a.th * 2
    n = len(d) // tsz
    rows = -(-n // a.cols)
    img = np.zeros((rows * a.th, a.cols * a.tw, 3), np.uint8)
    for t in range(n):
        x0, y0 = (t % a.cols) * a.tw, (t // a.cols) * a.th
        for y in range(a.th):
            for x in range(a.tw):
                c = int.from_bytes(d[t * tsz + (y * a.tw + x) * 2:
                                     t * tsz + (y * a.tw + x) * 2 + 2], "little")
                # bit15 is the OBJ-priority flag in 16bpp BGs, not opacity
                r, g, b = c & 0x1F, (c >> 5) & 0x1F, (c >> 10) & 0x1F
                img[y0 + y, x0 + x] = (r * 255 // 31, g * 255 // 31, b * 255 // 31)
    im = Image.fromarray(img).resize((a.cols * a.tw * a.scale, rows * a.th * a.scale),
                                     Image.NEAREST)
    if a.grid:
        dr = ImageDraw.Draw(im)
        for t in range(n):
            dr.rectangle([(t % a.cols) * a.tw * a.scale, (t // a.cols) * a.th * a.scale,
                          (t % a.cols + 1) * a.tw * a.scale - 1,
                          (t // a.cols + 1) * a.th * a.scale - 1], outline=(255, 0, 255))
    im.save(a.out)
    print("%d %dx%d tiles of 16bpp (%d cols) -> %s" % (n, a.tw, a.th, a.cols, a.out))


if __name__ == "__main__":
    main()
