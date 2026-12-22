#!/usr/bin/env python3
"""Drawer-shear cave for the tile printer at 0x0804293C (pass 228).

The printer's accumulation loop maps window nibble i to dest nibble i,
starting at i = [sp+0x44] (x - tile_col*8, i.e. x&7 for first tiles).
The window packing drops the low nibble of its first byte, so nibble 0
holds source pixel 2*wb+1 (odd offset only). For odd x&7 and for x&7=0
the first wanted pixel sits in nibble [sp+0x44] and the loop is right;
for even x&7 > 0 (the footer/pill case x&7=2, SJIS 2/4/6) the first
wanted pixel sits in nibble [sp+0x44]-1, so every glyph is drawn one
pixel left: pixel 0 dropped, pixel 1 lands at dest [sp+0x44], and the
last pixel (nibble [sp+0x44]+5, next glyph's pixel 0) spills into the
next dest cell - the sheared "N w Ga e" footer.

Fix: replace the loop-init at 0x08042BE0 (entry ptr = sp+r8+4, selector
ptr = base+r8) with a bl to a cave that computes the same pointers but
subtracts 4 from the selector pointer when [sp+0x44] is even and > 0.
Odd and 0 keep the original pointers exactly (0 also covers second
tiles, whose [sp+0x44] clamps to 0). The loop body is untouched: it
increments both pointers by 4 from the cave-set start.

Cave at 0x08104E00 in an unreferenced 0xFF run. Writes
patches/code_drawershear.tsv (hook row + cave row, decimal offset, old
hex, new hex) against the given base ROM and optionally a scratch ROM.
Verify every edit by read-back + capstone disasm.
"""
import sys

from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB
from keystone import Ks, KS_ARCH_ARM, KS_MODE_THUMB

BASE = 0x08000000
HOOK = 0x08042BE0
HOOK_LEN = 10                       # 5 instructions replaced
CAVE = 0x08104E00                   # 682 B unreferenced 0xFF run
PAD_END = 0x08104E00 + 682          # end of the run (exclusive)

# 16-bit instructions only: this mGBA core breaks on some Thumb-2 wide
# forms (see mk_pillunshear_cave.py). r0 is free: reloaded at 0x08042BEA.
CAVE_ASM = r"""
cave:
    ldr r1, =0x08689DA8         ; selector table base
    mov r3, r8
    add r3, sp, r3              ; entry ptr: sp + r8
    adds r3, #4                 ; entry index r8/4 (= [sp+0x44])
    mov r0, r8
    add r1, r1, r0              ; selector ptr: index r8/4 (default)
    # 16-bit ops only: keystone emits `ands` as a 32-bit Thumb-2
    # form here, which this core mishandles (pass 230: printer
    # storm + garbled collection). Parity via shift-and-compare:
    # r0 == r4 iff r4's low bit is 0.
    lsrs r0, r4, #1
    lsls r0, r0, #1
    cmp r0, r4
    bne .done                   ; odd x&7: window already aligned
    cmp r4, #0
    beq .done                   ; 0 (incl. second tiles): keep original
    subs r1, r1, #4             ; even > 0: first pixel in nibble -1
.done:
    bx lr
"""


def assemble(addr, text):
    body = "\n".join(line.split(";")[0] for line in text.splitlines())
    ks = Ks(KS_ARCH_ARM, KS_MODE_THUMB)
    enc, _ = ks.asm(body, addr=addr)
    return bytes(enc)


def main(argv):
    base_path = argv[1] if len(argv) > 1 else "rom/Hikaru no Go 2 (Japan).gba"
    tsv_path = argv[2] if len(argv) > 2 else "patches/code_drawershear.tsv"
    scratch_path = argv[3] if len(argv) > 3 else None
    base_bytes = open(base_path, "rb").read()
    rom = bytearray(base_bytes)
    # Hook bytes: mov r3,r8 / add r3,sp,r3 / adds r3,#4 / ldr r1,[pc,#0x70] / add r1,r8
    assert rom[HOOK - BASE:HOOK - BASE + HOOK_LEN].hex() == "43466b4404331c494144", \
        rom[HOOK - BASE:HOOK - BASE + HOOK_LEN].hex()
    assert all(b == 0xFF for b in rom[CAVE - BASE:PAD_END - BASE]), "cave padding not 0xFF"

    cave = assemble(CAVE, CAVE_ASM)
    print("cave size: %d bytes (budget %d)" % (len(cave), PAD_END - CAVE))
    assert len(cave) <= PAD_END - CAVE, "cave overruns padding"
    hook = assemble(HOOK, "bl 0x%08X" % CAVE) + b"\x00\x00" * 3
    assert len(hook) == HOOK_LEN, hook.hex()

    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    print("--- cave disasm ---")
    for ins in md.disasm(cave, CAVE):
        print("0x%08X: %-10s %s" % (ins.address, ins.mnemonic, ins.op_str))
    print("--- hook disasm ---")
    for ins in md.disasm(hook, HOOK):
        print("0x%08X: %-10s %s" % (ins.address, ins.mnemonic, ins.op_str))

    if scratch_path:
        rom[HOOK - BASE:HOOK - BASE + HOOK_LEN] = hook
        rom[CAVE - BASE:CAVE - BASE + len(cave)] = cave
        open(scratch_path, "wb").write(rom)
        rb = open(scratch_path, "rb").read()
        assert rb[HOOK - BASE:HOOK - BASE + HOOK_LEN] == hook
        assert rb[CAVE - BASE:CAVE - BASE + len(cave)] == cave
        print("read-back OK, wrote", scratch_path)

    with open(tsv_path, "w") as fh:
        fh.write("# pass 228: tile-printer (0x0804293C) accumulation-loop shear.\n"
                 "# Window packing drops the first byte's low nibble, so for even\n"
                 "# x&7 > 0 the first wanted pixel is in nibble [sp+0x44]-1, not\n"
                 "# [sp+0x44]; the loop drew every glyph one pixel left (footer\n"
                 "# 'NEW GAME' -> 'N w Ga e', pill/quiz/name pills sheared).\n"
                 "# Hook at 0x08042BE0 (loop init) branches to a cave at\n"
                 "# 0x08104E00 that subtracts 4 from the selector pointer when\n"
                 "# [sp+0x44] is even and > 0; odd and 0 (incl. second tiles)\n"
                 "# keep the original pointers. Generated by\n"
                 "# tools/mk_drawershear_cave.py.\n")
        fh.write("%d\t%s\t%s\n" % (HOOK - BASE, base_bytes[HOOK - BASE:HOOK - BASE + HOOK_LEN].hex(), hook.hex()))
        fh.write("%d\t%s\t%s\n" % (CAVE - BASE, base_bytes[CAVE - BASE:CAVE - BASE + len(cave)].hex(), cave.hex()))
    print("wrote", tsv_path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
