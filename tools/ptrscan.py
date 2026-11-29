#!/usr/bin/env python3
"""Scan a ROM for little-endian GBA pointers (0x08000000 | offset) into a string range.

Usage: ptrscan.py ROM LO HI [--step 4] [--ctx 16]
LO/HI are ROM offsets (inclusive LO, exclusive HI), hex or decimal.
Prints every hit site: address, pointer value, and whether it sits in a run of
consecutive same-base pointers (a pointer table) or stands alone (inline script).
"""
import sys
import struct


def num(s):
    return int(s, 0)


def main(argv):
    rom, lo, hi = argv[1], num(argv[2]), num(argv[3])
    step, ctx = 4, 16
    args = argv[4:]
    while args:
        if args[0] == "--step":
            step = num(args[1]); args = args[2:]
        elif args[0] == "--ctx":
            ctx = num(args[1]); args = args[2:]
        else:
            raise SystemExit("unknown arg %r" % args[0])
    data = open(rom, "rb").read()
    base = 0x08000000
    hit = []
    for off in range(0, len(data) - 4 + 1, step):
        v = struct.unpack_from("<I", data, off)[0]
        if v - base >= lo and v - base < hi:
            hit.append((off, v - base))
    print("# %d hits for string range 0x%X-0x%X (%d sites scanned)" % (len(hit), lo, hi, len(data) // step))
    for off, target in hit:
        # is this part of a longer run of pointers into the same 0x80000 block?
        run = 0
        while run * 4 < 64:
            v = struct.unpack_from("<I", data, off - run * 4)[0]
            if not (0x08000000 <= v < 0x08100000):
                break
            run += 1
        back = run - 1
        fwd = 0
        while fwd * 4 < 64:
            v = struct.unpack_from("<I", data, off + 4 + fwd * 4)[0]
            if not (0x08000000 <= v < 0x08100000):
                break
            fwd += 1
        print("0x%06X -> str 0x%06X  ptr-run %d before/%d after" % (off, target, back, fwd))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
