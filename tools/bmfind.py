#!/usr/bin/env python3
"""Find where a screen glyph is stored as an uncompressed bitmap in the ROM.

The engine stages label art from ROM; if a copy is stored 1bpp/2bpp row-major,
the on-screen ink mask of a label can be matched byte-exactly. Scans the whole
ROM for the mask of a screenshot box in several encodings.

    python3 tools/bmfind.py SHOT.png --box x:y:w:h [--rom ROM] [--tol 0]
"""
import argparse
import sys
from PIL import Image


def masks(png, x, y, w, h):
    im = Image.open(png).convert("RGB")
    px = im.load()
    # background of the options screen is the light stone wall; ink is white or black
    fg, ink = [], []
    for r in range(h):
        row_f = row_i = 0
        for c in range(w):
            red, green, blue = px[x + c, y + r]
            light = red > 200 and green > 200 and blue > 200
            dark = red < 80 and green < 80 and blue < 80
            row_f |= light << (w - 1 - c)
            row_i |= (light or dark) << (w - 1 - c)
        fg.append(row_f)
        ink.append(row_i)
    return {"fg": fg, "ink": ink}


def pack(rows, w, bits):
    """row-major bitmap; bits=1 (MSB-first) or 2 (2bpp, 2=fg 1=outline-ish)."""
    out = bytearray()
    for r in rows:
        if bits == 1:
            for byte in range((w + 7) // 8):
                sh = w - 8 * (byte + 1)
                out.append((r << -sh if sh < 0 else r >> sh) & 0xFF)
    return bytes(out)


def scan(rom, needle, tol):
    hits, start = [], 0
    if tol:
        n = len(needle)
        for i in range(len(rom) - n):
            d = sum(a != b for a, b in zip(rom[i:i + n], needle))
            if d <= tol:
                hits.append((i, d))
        return hits
    while True:
        i = rom.find(needle, start)
        if i < 0:
            return hits
        hits.append((i, 0))
        start = i + 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("shot")
    ap.add_argument("--box", required=True, help="x:y:w:h in screen pixels")
    ap.add_argument("--rom", default="rom/Hikaru no Go (Japan).gba")
    ap.add_argument("--tol", type=int, default=0)
    ap.add_argument("--widths", default="8,16,17,18,19,20,21,22,24,32,48")
    a = ap.parse_args()
    x, y, w, h = (int(v, 0) for v in a.box.split(":"))
    rom = open(a.rom, "rb").read()
    m = masks(a.shot, x, y, w, h)
    found = 0
    for kind, rows in m.items():
        for bits in (1,):
            for cw in [int(v, 0) for v in a.widths.split(",")]:
                if cw < w:
                    continue
                # mask rows are w bits wide; pad on the right to cw
                pad = [r << (cw - w) for r in rows]
                needle = pack(pad, cw, bits)
                for off, d in scan(rom, needle, a.tol)[:6]:
                    print("%s %dbpp w=%d -> %06X (mismatch %d)" % (kind, bits, cw, off, d))
                    found += 1
    # reversed bit order within bytes
    for kind, rows in m.items():
        rev = [int(format(r, "0%db" % w)[::-1], 2) for r in rows]
        for cw in [int(v, 0) for v in a.widths.split(",")]:
            if cw < w:
                continue
            pad = [r << (cw - w) for r in rev]
            needle = pack(pad, cw, 1)
            for off, d in scan(rom, needle, a.tol)[:6]:
                print("%s 1bpp-rev w=%d -> %06X (mismatch %d)" % (kind, cw, off, d))
                found += 1
    print("hits:", found)
    return 0


if __name__ == "__main__":
    sys.exit(main())
