#!/usr/bin/env python3
"""callerscan.py - run 11 STEP 2 probe: every Thumb BL call site to one target, with the
argument-setup halfwords before each site.

Why this exists: tools/blsites.py pre-filters the BL second halfword with
`lo & 0xF000 == 0xF000`, which forces bit13 (J1) = 1 and therefore MISSES every BL whose
J1 bit is 0 - roughly half of all BL sites. The "0 callers" readings for the printer-family
functions (producer 0x40DF0 / measure 0x40CBC / render 0x41100) taken via blsites.py are
therefore unsafe. This scanner uses the correct BL second-halfword mask: bits 15,14,12 are
fixed (1,1,1) and bit 13 (J1) is free, i.e. `(lo & 0xD000) == 0xD000`.

Thumb BL encoding (two halfwords at an even offset):
    hw1 = 11110 S imm10        (hw1 & 0xF800 == 0xF000)
    hw2 = 11 J1 1 J2 imm11     (bits 15,14 = 11; bit 12 = 1; J1 bit13 free; J2 bit11 free)
    S     = (hw1 >> 10) & 1
    J1    = (hw2 >> 13) & 1 ; J2 = (hw2 >> 11) & 1
    I1    = NOT(J1 XOR S) ; I2 = NOT(J2 XOR S)
    imm32 = S:I1:I2:imm10:imm11 (21-bit, sign-extended) ; offset = imm32 << 1
    target = (hw1_offset + 4) + offset          (file-offset space; add 0x08000000 for VA)

    python3 -X utf8 tools/callerscan.py ROM TARGET_HEX [START_HEX END_HEX] [--back N]
"""
import argparse
import struct


def scan(rom, target, start, end, back):
    sites = []
    for o in range(start, end - 3, 2):
        hw1 = rom[o] | (rom[o + 1] << 8)
        if hw1 & 0xF800 != 0xF000:
            continue
        hw2 = rom[o + 2] | (rom[o + 3] << 8)
        if hw2 & 0xD000 != 0xD000:  # bits 15,14,12 = 1,1,1 ; bit13 (J1) free
            continue
        s = (hw1 >> 10) & 1
        j1 = (hw2 >> 13) & 1
        j2 = (hw2 >> 11) & 1
        i1 = 1 - (j1 ^ s)          # NOT(J1 XOR S)
        i2 = 1 - (j2 ^ s)          # NOT(J2 XOR S)
        # Verified bit layout (matches tools/blsites.py, checked against the known
        # BL 0x4918 -> 0x726C): offset = S<<24 | I1<<23 | I2<<22 | imm10<<12 | imm11<<1,
        # sign bit = S (subtract 2^25 when set).
        off = (s << 24) | (i1 << 23) | (i2 << 22) | ((hw1 & 0x3FF) << 12) | ((hw2 & 0x7FF) << 1)
        if s:
            off -= 1 << 25
        tgt = (o + 4) + off
        if tgt in (target, target + 1):
            sites.append(o)
    return sites


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rom")
    ap.add_argument("target", type=lambda x: int(x, 0))
    ap.add_argument("start", nargs="?", type=lambda x: int(x, 0), default=0)
    ap.add_argument("end", nargs="?", type=lambda x: int(x, 0), default=None)
    ap.add_argument("--back", type=int, default=8,
                    help="halfwords of setup context to print before each site (default %(default)d)")
    a = ap.parse_args()
    rom = open(a.rom, "rb").read()
    end = a.end if a.end is not None else len(rom)
    sites = scan(rom, a.target, a.start, end, a.back)
    for o in sites:
        print("site %06X (VA 0x%08X):" % (o, 0x08000000 + o))
        lo = max(0, o - a.back * 2)
        for h in range(lo, o + 4, 2):
            hw = rom[h] | (rom[h + 1] << 8)
            tag = "  <-- BL" if h == o else ""
            print("  %06X: %04X%s" % (h, hw, tag))
    print("# %d BL call site(s) of 0x%X in [0x%X,0x%X)" % (len(sites), a.target, a.start, end))


if __name__ == "__main__":
    main()
