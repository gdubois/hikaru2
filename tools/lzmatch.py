#!/usr/bin/env python3
"""lzmatch.py - do the VRAM tile blocks vramfind could not match in ROM come from LZ77?

Chunks a VRAM dump into tile blocks (64 bytes = 8bpp 8x8 by default; CHUNK=32 for 4bpp),
keeps the non-flat ones below the BG-map area, drops the ones that appear verbatim in the
ROM image, then looks for the rest in the files `tools/gbagfx.py lz` unpacked. A zero here
means those tiles are built at run time (blitted), not stored - which is the answer you
need before hunting an atlas for them.

  python3 -X utf8 tools/gbagfx.py lz ROM --out work/g2recon/lz
  python3 -X utf8 tools/lzmatch.py work/g2recon/v.bin ROM work/g2recon/lz
"""
import os
import sys


def main():
    vram, rom, lzdir = sys.argv[1:4]
    CH = int(os.environ.get("CHUNK", "64"))
    v = open(vram, "rb").read()
    blocks = [(i * CH, v[i:i + CH]) for i in range(0, min(len(v), 0x18000) - CH + 1, CH)
              if len(set(v[i:i + CH])) > 1]          # tile data only; 0x18000+ is BG maps

    image = open(rom, "rb").read()
    misses = [(off, b) for off, b in blocks if image.find(b) < 0]
    print(f"non-flat {CH}B blocks: {len(blocks)}  absent from the ROM image: {len(misses)}")

    blobs = [(f, open(os.path.join(lzdir, f), "rb").read()) for f in sorted(os.listdir(lzdir))]
    hits = 0
    for off, b in misses:
        for f, d in blobs:
            at = d.find(b)
            if at >= 0:
                hits += 1
                print(f"  vram+0x{off:05X} -> LZ {f}+0x{at:05X}")
                break
    print(f"unmatched blocks found in the LZ corpus: {hits}/{len(misses)}")


if __name__ == "__main__":
    main()
