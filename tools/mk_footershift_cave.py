#!/usr/bin/env python3
"""Footer window-shift cave for the tile printer at 0x0804293C (pass 228).

The printer builds a 32-bit window r2 from the current glyph row, then
the accumulation loop maps window nibble i to tile position i, starting
at i = [sp+0x44] (= x & 7, the glyph's pixel offset inside its first
tile). Window nibble i is glyph pixel i, but it is drawn at tile
position i -- i.e. glyph pixel `phase` is drawn at position `phase`,
whereas glyph pixel 0 belongs at position `phase`. Every glyph is
drawn `phase` pixels left of its layout cell (footer x=2,10,18...:
"NEW GAME" -> "N w Ga e", glyphs overlapping their neighbour's stem).

Fix: shift the window left by phase*4 bits right after it is loaded,
at the convergence point 0x08042BB4 (both [sp+0x60] packing paths
meet there). Window nibble `phase` then holds glyph pixel 0 and the
existing D68/D88 masks and loop range draw it at tile position
`phase`. phase=0 (second tiles) shifts by 0, unchanged.

Hook replaces `ldr r1, [sp, #0x44]` + `cmp r1, #0` (4 bytes) with
`bl` to a cave at 0x081050AC (317 B unreferenced 0xFF run); the cave
re-executes both instructions and branches to 0x08042BB8. r0 is free
(it is overwritten at 0x08042BBA). 16-bit instructions only: this mGBA
core breaks on some Thumb-2 wide forms.

Writes patches/code_footershift.tsv (hook row + cave row, decimal
offset, old hex, new hex) against the given base ROM and optionally a
scratch ROM. Verify every edit by read-back + capstone disasm.
"""
import sys

from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB
from keystone import Ks, KS_ARCH_ARM, KS_MODE_THUMB

BASE = 0x08000000
HOOK = 0x08042BB4
HOOK_LEN = 4                        # ldr r1,[sp,#0x44] / cmp r1,#0
CAVE = 0x081050AC                   # 317 B unreferenced 0xFF run
PAD_END = 0x081050AC + 317          # end of the run (exclusive)

# JP glyph rows are stored pre-shifted (ink already at nibble `phase`);
# only EN ASCII glyphs (layout glyph ids 0xAFxx-0xB1xx, struct+0x08)
# have ink at nibble 0. JP SJIS ids (< 0xAF00) print unchanged.
CAVE_ASM = r"""
    ldr r0, [sp, #0x28]     ; struct ptr
    ldrh r0, [r0, #8]       ; current glyph id
    lsrs r0, r0, #8         ; high byte: EN >= 0xAF, JP SJIS <= 0x8E
    cmp r0, #0xAF
    blt .done
    ldr r0, [sp, #0x50]     ; phase at first tile (x & 7)
    ldr r1, [sp, #0x68]     ; current tile col + 1
    subs r1, r1, #1
    ldr r3, [sp, #0x2C]     ; first tile col (r3 dead after window load)
    cmp r1, r3
    bne .second            ; later tile: true phase = phase - 8
    lsls r0, r0, #2
    lsls r2, r2, r0         ; first tile: nibble `phase` <- glyph pixel 0
    b .done
.second:
    movs r1, #8
    subs r0, r1, r0         ; 8 - phase (right-shift nibbles)
    lsls r0, r0, #2
    lsrs r2, r2, r0         ; later tile: nibble 0 <- glyph pixel 8-phase
.done:
    ldr r1, [sp, #0x44]     ; restore hooked instruction 1
    cmp r1, #0              ; restore hooked instruction 2
    bx lr                   ; back to 0x08042BB8 (bl set lr)
"""


def assemble(addr, text):
    body = "\n".join(line.split(";")[0] for line in text.splitlines())
    ks = Ks(KS_ARCH_ARM, KS_MODE_THUMB)
    enc, _ = ks.asm(body, addr=addr)
    return bytes(enc)


def main(argv):
    base_path = argv[1] if len(argv) > 1 else "rom/Hikaru no Go 2 (Japan).gba"
    tsv_path = argv[2] if len(argv) > 2 else "patches/code_footershift.tsv"
    scratch_path = argv[3] if len(argv) > 3 else None
    base_bytes = open(base_path, "rb").read()
    rom = bytearray(base_bytes)
    assert rom[HOOK - BASE:HOOK - BASE + HOOK_LEN].hex() == "11990029", \
        rom[HOOK - BASE:HOOK - BASE + HOOK_LEN].hex()
    assert all(b == 0xFF for b in rom[CAVE - BASE:PAD_END - BASE]), "cave padding not 0xFF"

    cave = assemble(CAVE, CAVE_ASM)
    print("cave size: %d bytes (budget %d)" % (len(cave), PAD_END - CAVE))
    assert len(cave) <= PAD_END - CAVE, "cave overruns padding"
    hook = assemble(HOOK, "bl 0x%08X" % CAVE)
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
        fh.write("# pass 228: tile-printer (0x0804293C) glyph window phase.\n"
                 "# The accumulation loop draws window nibble i at tile\n"
                 "# position i, starting at i=[sp+0x44] (x&7); window nibble\n"
                 "# i is glyph pixel i, so every glyph renders `phase`\n"
                 "# pixels left of its layout cell (footer x=2,10,18...:\n"
                 "# 'NEW GAME' -> 'N w Ga e'). Hook at 0x08042BB4 (window\n"
                 "# load convergence) branches to a cave at 0x081050AC that\n"
                 "# shifts the window left by phase*4 bits before the masks\n"
                 "# and loop, so nibble `phase` holds glyph pixel 0.\n"
                 "# Generated by tools/mk_footershift_cave.py.\n")
        fh.write("%d\t%s\t%s\n" % (HOOK - BASE, base_bytes[HOOK - BASE:HOOK - BASE + HOOK_LEN].hex(), hook.hex()))
        fh.write("%d\t%s\t%s\n" % (CAVE - BASE, base_bytes[CAVE - BASE:CAVE - BASE + len(cave)].hex(), cave.hex()))
    print("wrote", tsv_path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
