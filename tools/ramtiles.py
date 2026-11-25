#!/usr/bin/env python3
"""Where do ROM art blocks live in RAM? Search RAM dumps for ROM byte windows.

    python3 tools/ramtiles.py ROM --tile 0x4F5EE0,0x4F5F00 --ram wram.bin iwram.bin \
        [--len 32] [--span N]

--span N also prints the longest run starting at each hit (how much of the ROM
window was copied contiguously), which distinguishes a full atlas mirror from a
single reused tile.
"""
import argparse


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--tile", required=True)
    ap.add_argument("--ram", required=True)
    ap.add_argument("--len", dest="ln", type=lambda x: int(x, 0), default=32)
    ap.add_argument("--span", type=lambda x: int(x, 0), default=0)
    a = ap.parse_args()
    rom = open(a.rom, "rb").read()
    bufs = [(f.split("/")[-1], open(f, "rb").read()) for f in a.ram.split(",")]
    for off in [int(v, 0) for v in a.tile.split(",")]:
        blk = rom[off:off + a.ln]
        print("ROM 0x%06X (%d B) %s" % (off, a.ln, blk[:8].hex()))
        for name, buf in bufs:
            p, hits = 0, []
            while True:
                k = buf.find(blk, p)
                if k < 0:
                    break
                span = a.ln
                if a.span:
                    while (span < a.span and k + span < len(buf)
                           and rom[off + (span % a.ln)] == buf[k + span]):
                        span += 1
                hits.append("0x%06X%s" % (k, (" span %d" % span) if a.span else ""))
                p = k + 1
            print("   %-14s %s" % (name, ", ".join(hits) if hits else "-"))


if __name__ == "__main__":
    main()
