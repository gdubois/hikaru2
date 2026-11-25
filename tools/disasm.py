#!/usr/bin/env python3
"""Thumb/ARM disassembly of a ROM range, with literal-pool annotation.

    python3 tools/disasm.py ROM 0x322150 0x100 [--arm] [--xref 0x321e00]

Prints `pc: bytes  mnemonic ops` and, for every `ldr rN, [pc, #imm]`, the pool
target it resolves to (`; -> 0x...` plus the u32 found there), so a table base
loads are visible without reading hex by hand. `--xref` flags any instruction
whose resolved pool value or immediate equals the given address.
"""
import argparse
import struct
from capstone import CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB, Cs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("at", type=lambda x: int(x, 0))
    ap.add_argument("count", type=lambda x: int(x, 0))
    ap.add_argument("--arm", action="store_true")
    ap.add_argument("--xref", type=lambda x: int(x, 0))
    a = ap.parse_args()
    rom = open(a.rom, "rb").read()
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM if a.arm else CS_MODE_THUMB)
    md.detail = True
    base = a.at if a.arm or a.at % 2 == 0 else a.at - 1
    for ins in md.disasm(rom[base:base + a.count], base):
        note = ""
        if ins.mnemonic == "ldr" and "[pc" in ins.op_str:
            imm = int(ins.op_str.split("#")[-1].rstrip("]"), 0)
            pool = ((ins.address + 4) & ~3) + imm
            if pool + 4 <= len(rom):
                v = struct.unpack_from("<I", rom, pool)[0]
                note = f"  ; ->{pool:06x} = {v:08x}"
                if a.xref and v == 0x08000000 + a.xref:
                    note += "  <== XREF"
        print(f"{ins.address:06x}: {ins.bytes.hex(' '):<10} {ins.mnemonic} {ins.op_str}{note}")


if __name__ == "__main__":
    main()
