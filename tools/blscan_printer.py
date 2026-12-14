#!/usr/bin/env python3
"""blscan_printer.py - run 11 STEP 2 probe: raw-pattern scan for Thumb BL
instructions whose target lands in the printer core (measure 0x40D00 / producer
0x40E90 / render 0x411E0 / printer-main 0x40DF0), to locate the per-surface call
sites and identify the name surface's hand-off (the gate for the render-time remap).

Scans the code region for the Thumb-2 BL halfword pattern (hw1[15:11]=11110,
hw2[15:14]=11), decodes each candidate target with capstone, and buckets callers
by target. False positives from data are possible; verify candidates by disasm.

    python3 -X utf8 tools/blscan_printer.py "rom/Hikaru no Go 2 (Japan).gba" [lo] [hi]
"""
import sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

LO_DEFAULT, HI_DEFAULT = 0x000000, 0x400000  # code region window (offsets)
PRINTER_LO, PRINTER_HI = 0x40C00, 0x43600     # printer core window


def scan(data, lo, hi):
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    md.detail = True
    hits = []
    for o in range(lo, hi - 4, 2):
        hw1 = (data[o] << 8) | data[o + 1]
        hw2 = (data[o + 2] << 8) | data[o + 3]
        if (hw1 & 0xF800) != 0xF000:
            continue
        if (hw2 & 0xC000) != 0xC000:
            continue
        for i in md.disasm(data[o:o + 4], 0x08000000 + o):
            if i.mnemonic == "bl" and i.operands:
                t = int(i.op_str, 16) - 0x08000000
                if PRINTER_LO <= t < PRINTER_HI:
                    hits.append((o, t))
    return hits


def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else "rom/Hikaru no Go 2 (Japan).gba"
    lo = int(sys.argv[2], 0) if len(sys.argv) > 2 else LO_DEFAULT
    hi = int(sys.argv[3], 0) if len(sys.argv) > 3 else HI_DEFAULT
    data = open(rom, "rb").read()
    hits = scan(data, lo, hi)
    print("BL callers into printer core 0x%05X-0x%05X (scan 0x%06X-0x%06X): %d"
          % (PRINTER_LO, PRINTER_HI, lo, hi, len(hits)))
    # bucket by target
    by_target = {}
    for caller, tgt in hits:
        by_target.setdefault(tgt, []).append(caller)
    for tgt in sorted(by_target):
        callers = by_target[tgt]
        print("\ntarget 0x%05X: %d caller(s)" % (tgt, len(callers)))
        # show caller regions compactly
        for c in callers[:40]:
            print("    caller 0x%06X" % c)
        if len(callers) > 40:
            print("    ... %d more" % (len(callers) - 40))


if __name__ == "__main__":
    main()