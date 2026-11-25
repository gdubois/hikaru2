#!/usr/bin/env python3
"""blsites.py - every BL call site to one target, with the argument setup above it.

The engine spawns objects with `bl 0x283A8(0x60, idx)`, so the question "who can ever
spawn this object?" is a scan of call sites, not a search for a pointer. Halfword-aligned
Thumb BL and ARM BL are both decoded; the 8 bytes before each site are disassembled so the
immediate(s) passed in r0/r1 are visible.

    python3 tools/blsites.py "rom/Hikaru no Go (Japan).gba" 0x283A8 [--back 8]
"""
import argparse
import struct
import sys

sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("target", type=lambda x: int(x, 0), help="function address (GBA offset)")
    ap.add_argument("--back", type=int, default=8, help="bytes of setup to disassemble before each site")
    a = ap.parse_args()
    rom = open(a.rom, "rb").read()
    dis = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    disa = Cs(CS_ARCH_ARM, CS_MODE_ARM)
    n = 0
    for addr in range(0, len(rom) - 4, 2):
        hi = struct.unpack_from("<H", rom, addr)[0]
        if hi & 0xF800 != 0xF000:
            continue
        lo = struct.unpack_from("<H", rom, addr + 2)[0]
        if lo & 0xF000 != 0xF000:
            continue
        s = (hi >> 10) & 1
        j1, j2 = (lo >> 13) & 1, (lo >> 11) & 1
        i1, i2 = int(j1 == 0 and j2 == 0), int(j2 == 0)  # ARM pseudocode NOR terms
        off = (s << 24) | (i1 << 23) | (i2 << 22) | ((hi & 0x3FF) << 12) | ((lo & 0x7FF) << 1)
        if s:
            off -= 1 << 25
        if addr + 4 + off not in (a.target, a.target + 1):
            continue
        lo_addr = max(0, addr - a.back)
        print(f"site {addr:06x} (thumb):")
        for ins in dis.disasm(rom[lo_addr:addr + 4], lo_addr):
            print(f"  {ins.address:06x}: {ins.bytes.hex(' '):<10} {ins.mnemonic} {ins.op_str}")
        n += 1
    for addr in range(0, len(rom) - 4, 4):
        w = struct.unpack_from("<I", rom, addr)[0]
        if w & 0xFE000000 == 0xFA000000 and addr + 8 + ((w & 0xFFFFFF) << 2) == a.target:
            print(f"site {addr:06x} (arm):")
            for ins in disa.disasm(rom[max(0, addr - a.back):addr + 4], max(0, addr - a.back)):
                print(f"  {ins.address:06x}: {ins.bytes.hex(' '):<10} {ins.mnemonic} {ins.op_str}")
            n += 1
    print(f"# {n} call site(s) of 0x{a.target:X} in {a.rom}")


if __name__ == "__main__":
    main()
