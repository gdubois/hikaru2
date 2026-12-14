#!/usr/bin/env python3
"""Carrier-blob <-> VRAM mapper + tile shape search (pass 126B).

Reusable probes from the narrow-name RE run, kept per AGENTS.md:

- ``map``: given a VRAM dump of a contiguous scene-start carrier load and two
  anchor offsets, verify the contiguous ROM->VRAM delta and print the ROM base
  (pass 126B: name-entry scene carrier = contiguous copy from ROM 0xF445E8,
  96 KB, verified on three tiles).
- ``shape``: search a buffer (ROM or VRAM dump) for tile blocks whose decoded
  non-zero pixels are a SUPERSET of a screen-measured ink mask. 4bpp (128 B
  window, both nibble orders) and 2bpp (64 B window, 4 pixel orders). The
  superset direction is ink-subset-of-tile; the earlier inverted test
  ((nz|ink)==ink) was void - it matched empty tiles.
- ``sheet``: render a byte range as 8x8 4bpp tiles (lo/hi nibble views).

Usage:
  gfx_carrier_map.py map  VRAM_DUMP ROM
  gfx_carrier_map.py shape ROM|VRAM_DUMP SCREEN_PNG X Y W H [--bpp 4|2] [--stride N]
  gfx_carrier_map.py sheet VRAM_DUMP OFF N [--hi]
"""
import sys
import struct

import numpy as np
from PIL import Image


def ink_mask(png, x, y, w, h):
    a = np.array(Image.open(png).convert("RGB")).astype(int)
    win = a[y:y + h, x:x + w]
    r, g, b = win[:, :, 0], win[:, :, 1], win[:, :, 2]
    ink = ((r > 200) & (g > 200) & (b > 200)) | \
          ((r < 60) & (g < 60) & (b < 60)) | \
          ((r > 90) & (b > 90) & (g < 80))
    return ink.reshape(h * w).astype(bool)


def cmd_map(vram_path, rom_path):
    u = np.frombuffer(open(vram_path, "rb").read(), dtype=np.uint8)
    d = open(rom_path, "rb").read()
    # anchors: first 128B window in the dump that occurs verbatim in ROM
    anchors = []
    for off in range(0, min(len(u), 0x2000), 128):
        win = u[off:off + 128]
        if not win.any():
            continue  # zero fill matches the first zero block in ROM; not an anchor
        i = d.find(win)
        if i >= 0:
            anchors.append((off, i))
    if not anchors:
        print("no verbatim anchor found")
        return
    off, rom = anchors[0]
    delta = rom - off
    print(f"anchors: {[(hex(o), hex(r)) for o, r in anchors[:6]]}")
    print(f"delta = ROM {hex(delta)} (VRAM byte b lives at ROM {hex(delta)}+b)")
    # verify across all anchors
    ok = all(d.find(u[o:o + 128]) == delta + o for o, _ in anchors)
    print("contiguous:", ok)


def cmd_shape(buf_path, png, x, y, w, h, bpp, stride):
    ink = ink_mask(png, x, y, w, h)
    buf = np.frombuffer(open(buf_path, "rb").read(), dtype=np.uint8)
    win = 128 if bpp == 4 else 64
    W = np.lib.stride_tricks.sliding_window_view(buf, win)[::stride]
    M = W.shape[0]
    out = []
    if bpp == 4:
        lo, hi = W & 15, (W >> 4) & 15
        for order in (0, 1):
            n = np.zeros((M, 2 * win), dtype=np.uint8)
            if order:
                n[:, 0::2] = hi
                n[:, 1::2] = lo
            else:
                n[:, 0::2] = lo
                n[:, 1::2] = hi
            nz = n != 0
            ok = (ink & ~nz).sum(axis=1) == 0
            out += [(int(i * stride), order) for i in np.flatnonzero(ok)[:40]]
    else:
        for hf in (0, 1):
            for cr in (0, 1):
                n = np.zeros((M, 256), dtype=np.uint8)
                for yy in range(h if h <= 16 else 16):
                    for xb in range(win // 16):
                        byte = W[:, yy * (win // 16) + xb] if win == 64 else None
                        if byte is None:
                            break
                        p = [(byte >> 6) & 3, (byte >> 4) & 3, (byte >> 2) & 3, byte & 3]
                        if cr:
                            p = p[::-1]
                        if not hf:
                            p = p[::-1]
                        for k in range(4):
                            n[:, yy * 16 + xb * 4 + k] = p[k]
                nz = n != 0
                ok = (ink & ~nz).sum(axis=1) == 0
                out += [(int(i * stride), (hf, cr)) for i in np.flatnonzero(ok)[:40]]
    print(out)


def cmd_sheet(vram_path, off, n, hi):
    u = np.frombuffer(open(vram_path, "rb").read(), dtype=np.uint8)
    img = Image.new("RGB", (n * 48, 48), (0, 0, 0))
    for k in range(n):
        t = u[off + k * 32: off + k * 32 + 32]
        px = np.zeros((64,), dtype=np.uint8)
        if hi:
            px[0::2] = (t >> 4) & 15
            px[1::2] = t & 15
        else:
            px[0::2] = t & 15
            px[1::2] = (t >> 4) & 15
        im2 = Image.fromarray(px.reshape(8, 8)).resize((48, 48), Image.NEAREST)
        img.paste(im2, (k * 48, 0))
    print(img)


def main(argv):
    c = argv[0]
    if c == "map":
        cmd_map(argv[1], argv[2])
    elif c == "shape":
        bpp = 4
        stride = 1
        if "--bpp" in argv:
            i = argv.index("--bpp")
            bpp = int(argv[i + 1])
            argv = argv[:i] + argv[i + 2:]
        if "--stride" in argv:
            i = argv.index("--stride")
            stride = int(argv[i + 1])
            argv = argv[:i] + argv[i + 2:]
        cmd_shape(argv[1], argv[2], int(argv[3]), int(argv[4]), int(argv[5]), int(argv[6]), bpp, stride)
    elif c == "sheet":
        hi = "--hi" in argv
        cmd_sheet(argv[1], int(argv[2], 0), int(argv[3]), hi)
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
