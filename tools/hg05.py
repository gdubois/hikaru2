#!/usr/bin/env python3
"""Regenerate the OBJ tile bytes an HG02+HG05 label pair streams into VRAM.

    python3 tools/hg05.py ROM decode PAIR_OFF [--out TILES.bin] [--png OUT.png] [--vram DUMP]

PAIR_OFF is the HG02 descriptor record; its HG05 glyph record follows it immediately.
Grammar (measured on this dump, pinned by tests/test_hg05.py):

  HG02: 'HG' 02 CD, u16 count, u16 first-tile, u16 ?, u16 ?, u16 0, u16 CD CD, then
        count x [u16 attr1][u16 attr0][u16 OBJ attrs - tile index = attrs & 0x3FF][u16 0]
  HG05: 'HG' 05 00, u16 count, u16 CD 04, u16 ?, u16 run bytes, u16 count, u16 CD CD,
        then count x [u32 data offset][u32 length], then the runs.

The runs are already hardware tiles: length/32 consecutive 4bpp planar 8x8 tiles, copied
verbatim as 32-byte DMA3 units to OBJ VRAM 0x10000 + (tile index + k)*32. There is no bit
interleave and no nibble expansion - the engine's "transform" is placement only.

Proof (both against `work/g2recon/tv.bin`, the committed f4400 title-screen VRAM dump):
pair 0xEF2744 regenerates tv.bin[0x10AC0:0x10FA0] byte-exact - 39 tiles, no mismatch; and
in a live f4400 replay the 26 tiles of pair 0xF54AF0 sit at OBJ tiles 0x250-0x269 =
VRAM 0x14A00-0x14D40 (per-block match, and painting those blocks changes the
`PUSH START BUTTON` band, which is what proves the objects read them).
"""
from __future__ import annotations

import argparse
import struct
import sys

OBJ_BASE = 0x10000  # 4bpp OBJ tile base (DISPCNT bit 13 == 0 in every title screen seen)

# OAM (shape, size) -> (w, h) px, the same table tools/objmap.py reads off live OAM.
SIZES = {(0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64),
          (1, 0): (16, 8), (1, 1): (32, 8), (1, 2): (32, 16), (1, 3): (64, 32),
          (2, 0): (8, 16), (2, 1): (8, 32), (2, 2): (16, 32), (2, 3): (32, 64)}


def item_dims(label, tiles: int) -> tuple[int, int]:
    """(w, h) px of one pair item: its OAM shape if the attrs name one, else the
    height-16 guess (`tiles * 4` px) the bar families without shape bits need."""
    wh = SIZES.get(((label[0] >> 14) & 3, (label[1] >> 14) & 3))
    if wh and wh[0] * wh[1] // 64 == max(tiles, 1):
        return wh
    return (8, 8) if tiles <= 1 else (tiles * 4, 16)


def parse(rom: bytes, off: int):
    """HG02 record at `off` plus its HG05 partner: (labels, runs, data_off)."""
    assert rom[off:off + 4] == b"HG\x02\xcd", f"no HG02 at {off:#x}"
    n = struct.unpack_from("<H", rom, off + 4)[0]
    labels = [struct.unpack_from("<4H", rom, off + 16 + 8 * i) for i in range(n)]
    h5 = off + 16 + 8 * n
    assert rom[h5:h5 + 4] == b"HG\x05\x00", f"HG02 at {off:#x} is not followed by HG05"
    cnt, run_bytes = struct.unpack_from("<H", rom, h5 + 4)[0], struct.unpack_from("<H", rom, h5 + 10)[0]
    runs = [struct.unpack_from("<II", rom, h5 + 16 + 8 * i) for i in range(cnt)]
    return labels, runs, run_bytes, h5 + 16 + 8 * cnt


def tiles(rom: bytes, off: int):
    """[(vram offset, 32-byte tile)] in OBJ-tile order for the pair at `off`."""
    labels, runs, run_bytes, data = parse(rom, off)
    out = []
    for (attr1, attr0, objattrs, _), (roff, ln) in zip(labels, runs):
        tile = objattrs & 0x3FF
        for k in range(ln // 32):
            out.append((OBJ_BASE + (tile + k) * 32, rom[data + roff + 32 * k:data + roff + 32 * k + 32]))
    out.sort()
    assert run_bytes == sum(len(t[1]) for t in out), "run bytes != summed tile bytes"
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("cmd", choices=["decode"])
    ap.add_argument("off", type=lambda x: int(x, 0))
    ap.add_argument("--out", help="write the contiguous VRAM span (0x10000 + base*32 ...)")
    ap.add_argument("--png", help="render every tile, 8 per row, as a strip")
    ap.add_argument("--vram", help="compare the span against a VRAM dump file (0x20000)")
    args = ap.parse_args()
    rom = open(args.rom, "rb").read()
    ts = tiles(rom, args.off)
    labels, runs, run_bytes, data = parse(rom, args.off)
    for (a1, a0, oa, _), (roff, ln), in zip(labels, runs):
        print(f"  label x={a1 & 511:3d} y={a0 & 255:3d} shape={(a1 >> 14) & 3} size={(a1 >> 12) & 3} "
              f"flip={(oa >> 12) & 3} tile={oa & 0x3FF:#05x} VRAM={OBJ_BASE + (oa & 0x3FF) * 32:#07x} "
              f"len={ln:4d} tiles={ln // 32:2d}")
    lo, hi = ts[0][0], ts[-1][0] + 32
    span = b"".join(t[1] for t in ts)
    assert hi - lo == len(span), "tile indices are not contiguous; span would have holes"
    print(f"{len(ts)} tiles, VRAM {lo:#07x}-{hi:#07x}, {len(span)} bytes from ROM {data:#06x}")
    if args.out:
        open(args.out, "wb").write(span)
    if args.vram:
        dv = open(args.vram, "rb").read()[lo:hi]
        bad = [i for i in range(0, len(span), 32) if span[i:i + 32] != dv[i:i + 32]]
        print(f"--vram {args.vram}: {len(ts) - len(bad)}/{len(ts)} tiles match"
              + ("" if not bad else f", bad at {[hex(lo + i) for i in bad]}"))
    if args.png:
        from PIL import Image
        cols, zoom = 8, 4
        rows = (len(ts) + cols - 1) // cols
        img = Image.new("RGB", (cols * 8 * zoom, rows * 8 * zoom), (60, 60, 60))
        d = img.load()
        for n, (_, blk) in enumerate(ts):
            for y in range(8):
                for x in range(8):
                    i = sum(((blk[4 * y + p] >> (7 - x)) & 1) << p for p in range(4))
                    c = (i * 17, i * 17, i * 17) if i else (0, 0, 0)
                    for dy in range(zoom):
                        for dx in range(zoom):
                            d[(n % cols * 8 + x) * zoom + dx, (n // cols * 8 + y) * zoom + dy] = c
        img.save(args.png)
        print(f"wrote {args.png}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
