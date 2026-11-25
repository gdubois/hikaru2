#!/usr/bin/env python3
"""Search RAM dumps and the ROM for byte patterns / u8-u16 sequences.

    python3 tools/ramhunt.py ROM wram.bin iwram.bin --seq 53,54,57,58 --u32 0x4F5EEC
--seq   comma list of decimal values; searched as u8 (both orders of pairs n/a) and as
        u16 LE / u16 BE, contiguous.
--u32   comma list of ROM offsets; searched as GBA pointer (offset+0x08000000) LE/BE and
        as bare u32/u16 LE/BE.
--pat   raw hex string (e.g. ec5e4f08) with ?? wildcards.
"""
import argparse
import re
import sys


def show(name, buf, pat, limit=40):
    n = 0
    for m in re.finditer(re.escape(pat) if isinstance(pat, bytes) else pat, buf, re.S):
        print("  %-9s 0x%06X %s" % (name, m.start(), pat[:12].hex() if isinstance(pat, bytes) else pat))
        n += 1
        if n >= limit:
            print("  ... capped")
            return n
    if not n:
        print("  %-9s -" % name)
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom"); ap.add_argument("files", nargs="*")
    ap.add_argument("--seq"); ap.add_argument("--u32"); ap.add_argument("--pat")
    ap.add_argument("--rom-hits", type=int, default=12)
    a = ap.parse_args()
    bufs = [("ROM", open(a.rom, "rb").read())]
    for f in a.files:
        bufs.append((f.split("/")[-1], open(f, "rb").read()))

    pats = []
    if a.seq:
        vals = [int(v) for v in a.seq.split(",")]
        pats.append(("u8", bytes(vals)))
        pats.append(("u16le", b"".join(v.to_bytes(2, "little") for v in vals)))
        pats.append(("u16be", b"".join(v.to_bytes(2, "big") for v in vals)))
        pats.append(("u8+1", bytes(v + 1 for v in vals)))
        pats.append(("u8|0x80", bytes(v | 0x80 for v in vals)))
    if a.u32:
        for off in [int(v, 0) for v in a.u32.split(",")]:
            pats.append(("ptr%06X le" % off, (off + 0x08000000).to_bytes(4, "little")))
            pats.append(("ptr%06X be" % off, (off + 0x08000000).to_bytes(4, "big")))
            pats.append(("off%06X le" % off, off.to_bytes(4, "little")))
            pats.append(("off%06X be" % off, off.to_bytes(4, "big")))
            pats.append(("off%06X u16" % off, (off & 0xFFFF).to_bytes(2, "little")))
    if a.pat:
        for p in a.pat.split(","):
            pats.append(("pat", bytes.fromhex(p)))

    for label, pat in pats:
        print("== %s %s" % (label, pat.hex()))
        for name, buf in bufs:
            n = 0
            start = 0
            while True:
                k = buf.find(pat, start)
                if k < 0:
                    break
                print("  %-12s 0x%06X" % (name, k))
                n += 1
                start = k + 1
                if n >= (a.rom_hits if name == "ROM" else 200):
                    print("  ... capped (%s)" % name)
                    break
            if not n:
                print("  %-12s -" % name)


if __name__ == "__main__":
    main()
