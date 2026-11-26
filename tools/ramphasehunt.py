#!/usr/bin/env python3
"""ramphasehunt.py - find screen-phase bytes: values constant within each phase, differing across.

  python3 tools/ramphasehunt.py work/g2recon/statedump \
      title:f0500,f0700 name:f0850 menu:f1400,f1800 [--max 0x20]

Dumps must be named FRAME_wram.bin / FRAME_iwram.bin in DIR (mgba_run.py
--ramdump FRAME:wram=.../FRAME:iwram=...). Prints u8 addresses stable within every
phase and mutually distinct across phases - the state variables a poke-warp hunts for.
This cracked the 2026-11-25 name-entry skip (0x0202A9A8, phase 0-6, tools/routes/warp_menu.txt).
"""
import argparse
import os
import re
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("phases", nargs="+", help="NAME:frame[,frame...]")
    ap.add_argument("--max", type=lambda x: int(x, 0), default=0x20, help="max u8 value (exclusive)")
    a = ap.parse_args()

    dump = {}
    for spec in a.phases:
        name, frames = spec.split(":", 1)
        bufs = []
        for region in ("wram", "iwram"):
            for fr in frames.split(","):
                p = os.path.join(a.dir, f"{fr}_{region}.bin")
                bufs.append((region, fr, open(p, "rb").read()))
        dump[name] = bufs
    if len(dump) < 2:
        sys.exit("need at least two phases")

    regions = {}
    for name, bufs in dump.items():
        for region, fr, buf in bufs:
            regions.setdefault(region, set()).add(len(buf))
    hits = 0
    for region, sizes in regions.items():
        n = min(sizes)
        for off in range(n):
            vals = {}
            ok = True
            for name, bufs in dump.items():
                v = next(b[off] for r, fr, b in bufs if r == region)
                if v >= a.max:
                    ok = False
                    break
                for r, fr, b in bufs:
                    if r == region and b[off] != v:
                        ok = False
                        break
                if not ok:
                    break
                vals[name] = v
            if not ok:
                continue
            vs = list(vals.values())
            if len(set(vs)) == len(vs):
                hits += 1
                print(f"{region} +0x{off:05X} " + " ".join(f"{k}={v:#04x}" for k, v in vals.items()))
    print(f"{hits} candidate addresses", file=sys.stderr)


if __name__ == "__main__":
    main()
