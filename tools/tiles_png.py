#!/usr/bin/env python3
"""Render any byte range (ROM or memory dump) as a tile grid PNG.

    python3 tools/tiles_png.py SRC --off 0x3C1E44 --len 4480 --tw 8 --th 16 \
        --fmt chunky --cols 10 --out work/gfx/font.png

fmt: chunky (4bpp, low nibble = left), gba (4bpp planar), 8bpp,
1bpp (high bit = left), 1bh (1bpp, low bit = left).
"""
import argparse


def decode(d, fmt, tw, th):
    if fmt == "gba":
        # GBA 4bpp tile: 32 B, row-major nibbles - byte 4*y + x//2, low nibble left
        return [(d[(y // 8) * (tw // 8) * 32 + (y % 8) * 4 + (x % 8) // 2]
                 >> (4 * (x % 2))) & 0xF
                for y in range(th) for x in range(tw)]
    if fmt == "chunky":
        return [(d[y * (tw // 2) + x // 2] >> (4 * (x & 1))) & 0xF
                for y in range(th) for x in range(tw)]
    if fmt == "8bpp":
        return list(d[:tw * th])
    if fmt == "1bpp":
        return [(d[y * (tw // 8) + x // 8] >> (7 - x % 8)) & 1
                for y in range(th) for x in range(tw)]
    if fmt == "1bh":
        return [(d[y * (tw // 8) + x // 8] >> (x % 8)) & 1
                for y in range(th) for x in range(tw)]
    raise SystemExit("bad fmt: " + fmt)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("--off", type=lambda v: int(v, 0), default=0)
    ap.add_argument("--len", type=lambda v: int(v, 0), default=0)
    ap.add_argument("--tw", type=int, default=8)
    ap.add_argument("--th", type=int, default=8)
    ap.add_argument("--fmt", default="chunky")
    ap.add_argument("--cols", type=int, default=10)
    ap.add_argument("--scale", type=int, default=4)
    ap.add_argument("--pal", help="palette dump (RGB555 LE) to colour the tiles")
    ap.add_argument("--palidx", type=int, default=0, help="palette bank offset in entries")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    data = open(a.src, "rb").read()
    d = data[a.off:a.off + (a.len or len(data) - a.off)]
    tsize = {"gba": (a.tw // 8) * (a.th // 8) * 32, "chunky": a.tw * a.th // 2,
             "8bpp": a.tw * a.th}.get(a.fmt, a.tw * a.th // 8)
    n = len(d) // tsize
    px = []
    for t in range(n):
        px.extend(decode(d[t * tsize:(t + 1) * tsize], a.fmt, a.tw, a.th))

    pal = [(i * 17, i * 17, i * 17) for i in range(16)]
    if a.pal:
        import struct
        pb = open(a.pal, "rb").read()
        pal = []
        for i in range(16):
            v = struct.unpack_from("<H", pb, (a.palidx + i) * 2)[0]
            pal.append(((v & 0x1F) * 8, ((v >> 5) & 0x1F) * 8, ((v >> 10) & 0x1F) * 8))

    from PIL import Image
    rows = (n + a.cols - 1) // a.cols
    img = Image.new("RGB", (a.cols * a.tw, rows * a.th))
    for t in range(n):
        tx, ty = t % a.cols, t // a.cols
        for y in range(a.th):
            for x in range(a.tw):
                img.putpixel((tx * a.tw + x, ty * a.th + y), pal[px[t * tsize + y * a.tw + x] % 16])
    img = img.resize((img.width * a.scale, img.height * a.scale), Image.NEAREST)
    img.save(a.out)
    print("%d tiles (%dx%d %s) -> %s" % (n, a.tw, a.th, a.fmt, a.out))


if __name__ == "__main__":
    main()
