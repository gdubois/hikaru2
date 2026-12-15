#!/usr/bin/env python3
"""remap_disasm.py - run 11 STEP 2/3 debug probe: disassemble the render-time remap
patch's hook site (0x08043254), the type==1 producer (0x08040DF0), and - on a patched
ROM - the free-space trampoline the hook branches to. Verifies the producer call target
and ARM/Thumb mode so an empty-pill failure can be localised (bad call mode => producer
never runs => queue never fills => name surface renders blank)."""
import sys
from capstone import *


def dis(rom, cpu_off, nbytes, mode, label):
    md = Cs(CS_ARCH_ARM, mode)
    off = cpu_off - 0x08000000
    print("--- %s @ 0x%08x ---" % (label, cpu_off))
    out = []
    for i in md.disasm(rom[off:off + nbytes], cpu_off):
        print("  0x%08x: %-20s %s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
        out.append(i)
    return out


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "work/nameremap/scratch.gba"
    rom = open(path, "rb").read()
    print("=== %s ===" % path)
    dis(rom, 0x08043234, 0x28, CS_MODE_THUMB, "dispatcher (thumb)")
    dis(rom, 0x08040DF0, 0x20, CS_MODE_THUMB, "producer 0x40df0 (thumb)")
    dis(rom, 0x08040DF0, 0x20, CS_MODE_ARM, "producer 0x40df0 (arm)")
    hook = dis(rom, 0x08043254, 0x10, CS_MODE_THUMB, "hook site 0x43254 (thumb)")
    for i in hook:
        if i.mnemonic in ("bl", "blx") and i.op_str.startswith("#"):
            tgt = int(i.op_str[1:], 16) & ~1
            print("--- following hook -> trampoline @ 0x%08x ---" % tgt)
            dis(rom, tgt, 0x90, CS_MODE_THUMB, "trampoline (thumb)")
            break


if __name__ == "__main__":
    main()