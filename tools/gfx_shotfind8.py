#!/usr/bin/env python3
"""gfx_shotfind8.py - non-4bpp sibling of gfx_shotfind: VRAM tiles that paint a shot colour.

Scans every 64-byte window (8bpp: 1 byte/pixel) and every 16-byte window (2bpp:
2 bits/pixel) of a VRAM dump, decodes through the flat 256-word BG (or OBJ)
palette - both formats index the palette directly, no 4bpp bank split - and keeps
windows that place their non-zero-index pixels exactly on the shot's pixels
somewhere near --at (index 0 is don't-care: transparent over the shot's own
backdrop). Anti-aliased glyphs work because the match is pixel-exact through the
palette, not class-based.

    python3 -X utf8 tools/gfx_shotfind8.py VRAM PAL SHOT --rgb RRGGBB \
        [--at X:Y] [--pad P] [--min N] [--vram-lo OFF --vram-hi OFF] [--tiles PNG]
"""
import argparse
import sys

import numpy as np
from PIL import Image

SYM = ".#o+*=-x%&$@!"


def g5(v):
    return (v << 3 | v >> 2) & 0xFF


def pal_flat(pal, obj):
    """8/2bpp draw through a flat 256-word palette: BG words 0-255, OBJ words 256-511."""
    base = obj * 256
    return np.array([(g5(int(pal[base + v]) & 31),
                      g5((int(pal[base + v]) >> 5) & 31),
                      g5((int(pal[base + v]) >> 10) & 31)) for v in range(256)],
                    np.int16)


def dec8(raw):
    return raw[:64].reshape(8, 8).astype(np.int32)


def dec2(raw):
    b = raw[:16]
    out = np.zeros((8, 8), np.int32)
    for y in range(8):
        for x in range(8):
            byte = int(b[2 * y + x // 4])
            out[y, x] = ((byte >> (x % 4)) & 1) | (((byte >> (x % 4 + 4)) & 1) << 1)
    return out


def main(argv=None):
    argv = argv or sys.argv
    ap = argparse.ArgumentParser(prog="gfx_shotfind8", description=__doc__.splitlines()[0])
    ap.add_argument("vram"); ap.add_argument("pal"); ap.add_argument("shot")
    ap.add_argument("--rgb", required=True)
    ap.add_argument("--at", help="glyph box anchor X:Y in screen px (search +-pad)")
    ap.add_argument("--pad", type=int, default=12)
    ap.add_argument("--min", type=int, default=6, help="min ink pixels inside the tile")
    ap.add_argument("--vram-lo", type=lambda x: int(x, 0), default=0)
    ap.add_argument("--vram-hi", type=lambda x: int(x, 0), default=0x8000)
    ap.add_argument("--tiles", help="write the matching tiles to this PNG")
    a = ap.parse_args(argv[1:])

    vr = np.frombuffer(open(a.vram, "rb").read(), np.uint8)
    pal = np.frombuffer(open(a.pal, "rb").read(), np.uint16)
    sh = np.asarray(Image.open(a.shot).convert("RGB"), np.uint8).astype(np.int16)
    want = np.array([int(a.rgb[i:i + 2], 16) for i in (0, 2, 4)], np.int16)
    hit = (sh == want).all(axis=2)
    ys, xs = np.nonzero(hit)
    if not len(xs):
        sys.exit(f"{a.rgb} not present in the shot")
    cx, cy = (int(v, 0) for v in a.at.replace(",", ":").split(":")) if a.at \
        else (int(xs.mean()), int(ys.mean()))
    print(f"{a.rgb}: {len(xs)} px on screen, anchor {cx},{cy}")

    pals = {"bg": pal_flat(pal, 0), "obj": pal_flat(pal, 1)}
    for name, cb in pals.items():
        widx = [v for v, c in enumerate(cb) if (c == want).all()]
        if widx:
            print(f"  {name} pal: ink idx {widx}")
    found = []
    hi = min(a.vram_hi, len(vr) - 64)
    for off in range(a.vram_lo, hi + 1, 16):
        cands = [(off, "8bpp", dec8(vr[off:off + 64]))]
        if off + 16 <= len(vr):
            cands.append((off, "2bpp", dec2(vr[off:off + 16])))
        for o, fmt, idx in cands:
            for name, cb in pals.items():
                dec = cb[idx]
                ink = (dec == want).all(axis=2)
                if ink.sum() < a.min:
                    continue
                for oy in range(cy - a.pad, cy + a.pad - 1):
                    for ox in range(cx - a.pad, cx + a.pad - 1):
                        win = sh[oy:oy + 8, ox:ox + 8]
                        if win.shape != (8, 8):
                            continue
                        ok = (dec == win).all(axis=2) | (idx == 0)
                        if ok.all():
                            found.append((o, fmt, name, ox, oy, int(ink.sum())))
    print(f"{len(found)} tile/offset/pal matches")
    seen = {}
    for off, fmt, b, ox, oy, k in found:
        seen.setdefault((off, fmt, b), []).append((ox, oy, k))
    for (off, fmt, b), v in sorted(seen.items()):
        raw = vr[off:off + (64 if fmt == "8bpp" else 16)]
        n = (dec8(raw) if fmt == "8bpp" else dec2(raw)).astype(int)
        print(f"VRAM {off:#07x} {fmt} {b} pal: offsets " +
              ", ".join(f"{ox},{oy}({k})" for ox, oy, k in v[:8]))
        for r in range(8):
            print("   " + "".join(SYM[min(int(x), 15)] for x in n[r]))
    if a.tiles and seen:
        im = Image.new("RGB", (8 * len(seen), 8), 0)
        for i, ((off, fmt, b), _) in enumerate(sorted(seen.items())):
            raw = vr[off:off + (64 if fmt == "8bpp" else 16)]
            idx = dec8(raw) if fmt == "8bpp" else dec2(raw)
            px = pals[b][idx].astype(np.uint8)
            im.paste(Image.fromarray(px), (8 * i, 0))
        im.save(a.tiles)
    return 0


if __name__ == "__main__":
    sys.exit(main())