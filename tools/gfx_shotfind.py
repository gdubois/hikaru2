#!/usr/bin/env python3
"""gfx_shotfind.py - find the VRAM tile whose pixels equal a colour class in a shot.
Drawn card values and status badges are not text slots: they are 4bpp OBJ/BG tiles streamed
verbatim from a container, so the screen box alone says nothing about where they live. This
tool inverts the screenshot: take a colour the glyph owns (its ink, e.g. the yellow "9" or
the badge red) and scan every tile window in a VRAM dump for one that, decoded through a
palette bank, paints exactly that colour where the shot has it and no colour where the shot
has none (index 0 = transparent, so the surrounding class must be neither ink colour).
The unknown is the glyph's origin inside the object, so every offset in --at/--box is tried.
    gfx_shotfind.py VRAM PAL SHOT --rgb RRGGBB [--bank B ...] [--at X:Y] [--pad P]
                         [--vram-lo OFF --vram-hi OFF] [--tiles PNG]
Palette bank = 16-colour index into the 512-byte PRAM dump; GBA PRAM is words 0-255, so
BG pal 0-7 = banks 0-7, OBJ pal 0-7 = banks 8-15 in this file's word indexing.
"""
import argparse
import sys

import numpy as np
from PIL import Image

SYM = ".#o+*=-x%&$@!"


def g5(v):
    return (v << 3 | v >> 2) & 0xFF


def bank_cols(pal, bank):
    out = []
    for v in range(16):
        c = int(pal[bank * 16 + v]) & 0x7FFF
        out.append((g5(c & 31), g5((c >> 5) & 31), g5((c >> 10) & 31)))
    return out


def main(argv=None):
    argv = argv or sys.argv
    ap = argparse.ArgumentParser(prog="gfx_shotfind", description=__doc__.splitlines()[0])
    ap.add_argument("vram")
    ap.add_argument("pal")
    ap.add_argument("shot")
    ap.add_argument("--rgb", required=True, help="RRGGBB class colour the glyph owns")
    ap.add_argument("--bank", action="append", type=lambda x: int(x, 0),
                    help="palette bank(s) to try (default 8-15, the OBJ half)")
    ap.add_argument("--at", help="glyph box anchor X:Y in screen px (search +-pad)")
    ap.add_argument("--pad", type=int, default=12)
    ap.add_argument("--min", type=int, default=6, help="min class pixels inside the tile")
    ap.add_argument("--vram-lo", type=lambda x: int(x, 0), default=0x10000)
    ap.add_argument("--vram-hi", type=lambda x: int(x, 0), default=0x1FFFF)
    ap.add_argument("--tiles", help="write the matching tiles to this PNG (4bpp, own bank)")
    a = ap.parse_args(argv[1:])

    vr = np.frombuffer(open(a.vram, "rb").read(), np.uint8)
    pal = np.frombuffer(open(a.pal, "rb").read(), np.uint16)
    sh = np.asarray(Image.open(a.shot).convert("RGB"), np.uint8).astype(np.int16)
    want = np.array([int(a.rgb[i:i + 2], 16) for i in (0, 2, 4)], np.int16)
    hit = (sh == want).all(axis=2)
    ys, xs = np.nonzero(hit)
    if not len(xs):
        sys.exit(f"{a.rgb} not present in the shot")
    if a.at:
        cx, cy = (int(v, 0) for v in a.at.replace(",", ":").split(":"))
    else:
        cx, cy = int(xs.mean()), int(ys.mean())
    print(f"{a.rgb}: {len(xs)} px on screen, centroid {cx},{cy}; "
          f"box x{xs.min()}-{xs.max()} y{ys.min()}-{ys.max()}")
    banks = a.bank or list(range(8, 16))
    cols = {b: bank_cols(pal, b) for b in banks}
    for b in banks:
        if any(c == tuple(int(v) for v in want) for c in cols[b]):
            print(f"  bank {b}: idx {[v for v, c in enumerate(cols[b]) if c == tuple(int(v) for v in want)]}")

    found = []
    for off in range(a.vram_lo, min(a.vram_hi, len(vr) - 32) + 1, 32):
        raw = vr[off:off + 32]
        n = np.stack([raw & 15, raw >> 4]).T.reshape(8, 8)
        for b in banks:
            cb = cols[b]
            ink = np.array([c == tuple(int(v) for v in want) for c in cb])
            dark = np.isin(n, np.nonzero(~ink)[0])      # any non-ink colour = must be absent
            inkmask = ink[n]
            if inkmask.sum() < a.min:
                continue
            for oy in range(cy - a.pad, cy + a.pad - 1):
                for ox in range(cx - a.pad, cx + a.pad - 1):
                    win = sh[oy:oy + 8, ox:ox + 8]
                    if win.shape != (8, 8):
                        continue
                    onscreen = (win == want).all(axis=2)
                    if (inkmask == onscreen).all() and not (inkmask & ~onscreen).any():
                        found.append((off, b, ox, oy, int(inkmask.sum())))
    print(f"{len(found)} tile/offset/bank matches")
    seen = {}
    for off, b, ox, oy, k in found:
        seen.setdefault((off, b), []).append((ox, oy, k))
    for (off, b), v in sorted(seen.items()):
        idx = (off - 0x10000) // 32
        raw = vr[off:off + 32]
        n = np.stack([raw & 15, raw >> 4]).T.reshape(8, 8)
        print(f"VRAM {off:#07x} tile {idx:#x} bank {b}: offsets " +
              ", ".join(f"{ox},{oy}({k})" for ox, oy, k in v[:6]))
        for r in range(8):
            print("   " + "".join(SYM[int(x)] for x in n[r]))
    if a.tiles and seen:
        im = Image.new("RGB", (8 * len(seen), 8 * len(banks)), 0)
        px = im.load()
        for i, ((off, b), _) in enumerate(sorted(seen.items())):
            raw = vr[off:off + 32]
            n = np.stack([raw & 15, raw >> 4]).T.reshape(64)
            for j, v in enumerate(n):
                px[(i % len(seen)) * 8 + j % 8, (i // len(seen)) * 8 + j // 8] = cols[b][int(v)]
        im.save(a.tiles)
    return 0


if __name__ == "__main__":
    sys.exit(main())
