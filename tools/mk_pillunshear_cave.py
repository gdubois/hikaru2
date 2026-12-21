#!/usr/bin/env python3
"""Drawer-hook synthesis cave for the name-entry pill (pass 217, pair fix).

Hook at 0x08007316 (SAD store, displaced `str r0,[r2]` + `movs r7,#0xC0`
replayed at the end). On row 0 with B == 0x020329B8 (the pill band), the
cave synthesizes the pill band tiles directly from the live name string:
6 {u16 code, u16 glyph-id} entries at 0x0202FFB8 (low halfword = ASCII).
Clean-atlas slice P = 0x0880C57C + 36*code, 12 rows x 3 bytes, 2bpp
nibbles (high nibble first); tile row r = glyph row r+2, glyph pixels 0-5
at nibbles 1-6, tones +6 (1->7, 2->8, 3->9, as the validated stager pack).

The pill tilemap (base 0xF000 in the VRAM dump) pairs two tiles per glyph
position: row 3 cols 16-21 = tiles [1, 2, 5, 7, 9, 11] and row 4 =
[3, 4, 6, 8, 10, 12], so glyph k uses tiles (1,3), (2,4), (5,6), (7,8),
(9,10), (11,12). The pass-217 cave wrote tile k+1 from char k only, so the
bottom row showed the wrong char (tile 3 = char 2 under tile 1 = char 0)
and glyphs 3-5 used the engine's sheared tiles 7-12. This builder writes
each char into BOTH of its pair tiles: tile = 2k+1+j for k >= 2, k+1+2j
for k < 2 (j = 0 top, 1 bottom). Data writes only; all registers preserved
(.synth6 pushes/pops r0-r2, r4-r7, lr; the cave pushes {r0-r7, lr}).

Cave at 0x081BDA04 (842 B unreferenced zero run; 0x08FFxxxx caves do not
execute on this mGBA core). Writes patches/code_pillunshear.tsv (hook row +
cave row, decimal offset, old hex, new hex) against the given base ROM and
optionally a scratch ROM with the cave applied. Verify every edit by
read-back + capstone disasm.
"""
import sys

from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB
from keystone import Ks, KS_ARCH_ARM, KS_MODE_THUMB

BASE = 0x08000000
HOOK = 0x08007316
CAVE = 0x081BDA04      # 842 B unreferenced zero run
PAD_END = 0x081BDD4E   # end of the zero run (exclusive)

CAVE_ASM = r"""
cave:
    str r0, [r2]            ; displaced 0x08007316 (registers still pristine)
    movs r7, #0xC0          ; displaced 0x08007318 (before push: pop restores it)
    push {r0-r7, lr}        ; 16-bit form only: 32-bit push.w breaks this core
    ldr r1, =0x020329B8     ; SAD == B + (row<<12): row-0 pill band only
    cmp r0, r1
    bne .restore
    mov r4, r0              ; r4 = B
    movs r5, #0             ; r5 = char index k
.char_loop:
    ldr r7, =0x0202FFB8     ; name entries: {u16 code, u16 glyph-id} x6
    lsls r0, r5, #2         ; 4*k
    ldrh r6, [r7, r0]       ; code (low halfword)
    cmp r6, #0x20
    blo .blank
    cmp r6, #0x7E
    bhi .blank
    b .have_code
.blank:
    movs r6, #0x20          ; space (blank glyph)
.have_code:
    lsls r0, r6, #5         ; 32*code
    lsls r1, r6, #2         ; 4*code
    adds r0, r0, r1         ; 36*code
    ldr r1, =0x0880C57C
    adds r0, r0, r1         ; r0 = P (glyph slice base)
    mov r6, r0              ; r6 = P (row loop clobbers r0 with store offset)
    movs r7, #0             ; r7 = j (0 = top tile, 1 = bottom tile)
.tile_loop:
    cmp r5, #2
    blo .small_t
    lsls r1, r5, #1
    adds r1, r1, #1
    adds r1, r1, r7         ; tile = 2k+1+j
    b .have_tile
.small_t:
    adds r1, r5, #1
    adds r1, r1, r7
    adds r1, r1, r7         ; tile = k+1+2j
.have_tile:
    lsls r1, r1, #5         ; 32*tile
    adds r1, r1, r4         ; r1 = dest = B + 32*tile
    movs r2, #0             ; r2 = tile row r
.row_loop:
    lsls r3, r2, #1         ; 2r
    adds r3, r3, r2         ; 3r
    adds r3, r3, #6         ; 3*(r+2)
    adds r3, r3, r6         ; r3 = src = P + 3*(r+2)
    bl .synth6              ; -> r3 = word (px 0-5 at nibbles 1-6)
    lsls r0, r2, #2
    str r3, [r1, r0]
    adds r2, r2, #1
    cmp r2, #8
    blo .row_loop
    adds r7, r7, #1
    cmp r7, #2
    blo .tile_loop
    adds r5, r5, #1
    cmp r5, #6
    blo .char_loop
.restore:
    pop {r0-r7, pc}
.synth6:                    ; r3 = src (3 atlas bytes) -> r3 = word
    push {r0-r2, r4-r7, lr}
    ldrb r4, [r3]           ; b0
    ldrb r5, [r3, #1]       ; b1
    ldrb r6, [r3, #2]       ; b2
    lsrs r0, r4, #4         ; b0.hi -> nibble 1
    lsls r0, r0, #4
    lsls r1, r4, #28        ; b0.lo -> nibble 2 (shift pair: mGBA drops
    lsrs r1, r1, #28        ; the 32-bit ands #0xF keystone emits)
    lsls r1, r1, #8
    adds r0, r0, r1
    lsrs r1, r5, #4         ; b1.hi -> nibble 3
    lsls r1, r1, #12
    adds r0, r0, r1
    lsls r1, r5, #28        ; b1.lo -> nibble 4
    lsrs r1, r1, #28
    lsls r1, r1, #16
    adds r0, r0, r1
    lsrs r1, r6, #4         ; b2.hi -> nibble 5
    lsls r1, r1, #20
    adds r0, r0, r1
    lsls r1, r6, #28        ; b2.lo -> nibble 6
    lsrs r1, r1, #28
    lsls r1, r1, #24
    adds r0, r0, r1
    movs r2, #1             ; nibble counter 1..6
.plus_loop:
    lsls r3, r2, #2
    movs r7, r0
    lsrs r7, r7, r3
    lsls r7, r7, #28        ; nibble -> low bits (shift pair, no ands)
    lsrs r7, r7, #28
    beq .plus_next
    movs r7, #6
    lsls r7, r7, r3
    adds r0, r0, r7         ; tone +6 (1->7, 2->8, 3->9)
.plus_next:
    adds r2, r2, #1
    cmp r2, #7
    bls .plus_loop
    mov r3, r0
    pop {r0-r2, r4-r7, pc}
"""


def assemble(addr, text):
    body = "\n".join(line.split(";")[0] for line in text.splitlines())
    ks = Ks(KS_ARCH_ARM, KS_MODE_THUMB)
    enc, _ = ks.asm(body, addr=addr)
    return bytes(enc)


def main(argv):
    base_path = argv[1] if len(argv) > 1 else "rom/Hikaru no Go 2 (Japan).gba"
    tsv_path = argv[2] if len(argv) > 2 else "patches/code_pillunshear.tsv"
    scratch_path = argv[3] if len(argv) > 3 else None
    rom = bytearray(open(base_path, "rb").read())
    assert rom[HOOK - BASE:HOOK - BASE + 2].hex() == "1060", rom[HOOK - BASE:HOOK - BASE + 2].hex()
    assert rom[HOOK - BASE + 2:HOOK - BASE + 4].hex() == "c027", rom[HOOK - BASE + 2:HOOK - BASE + 4].hex()
    assert all(b == 0 for b in rom[CAVE - BASE:PAD_END - BASE]), "cave padding not zero"

    cave = assemble(CAVE, CAVE_ASM)
    print("cave size: %d bytes (budget %d)" % (len(cave), PAD_END - CAVE))
    assert len(cave) <= PAD_END - CAVE, "cave overruns padding"
    hook = assemble(HOOK, "bl 0x%08X" % CAVE)
    assert len(hook) == 4, hook.hex()

    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    print("--- cave disasm ---")
    for ins in md.disasm(cave, CAVE):
        print("0x%08X: %-10s %s" % (ins.address, ins.mnemonic, ins.op_str))
    print("--- hook disasm ---")
    for ins in md.disasm(hook, HOOK):
        print("0x%08X: %-10s %s" % (ins.address, ins.mnemonic, ins.op_str))

    if scratch_path:
        rom[HOOK - BASE:HOOK - BASE + 4] = hook
        rom[CAVE - BASE:CAVE - BASE + len(cave)] = cave
        open(scratch_path, "wb").write(rom)
        rb = open(scratch_path, "rb").read()
        assert rb[HOOK - BASE:HOOK - BASE + 4] == hook
        assert rb[CAVE - BASE:CAVE - BASE + len(cave)] == cave
        print("read-back OK, wrote", scratch_path)

    base_bytes = open(base_path, "rb").read()
    with open(tsv_path, "w") as fh:
        fh.write("# pass 217 + pair fix: drawer-hook pill synthesis cave. Hook at the SAD store\n"
                 "# 0x08007316 (displaced str/movs replayed); cave at 0x081BDA04 in an\n"
                 "# 842 B unreferenced zero run (0x08FFxxxx caves do not execute here).\n"
                 "# On row 0 with B == 0x020329B8 the cave rewrites band tiles 1-12\n"
                 "# (both rows of every glyph pair: (1,3),(2,4),(5,6),(7,8),(9,10),\n"
                 "# (11,12)) from the live name entries at 0x0202FFB8 ({u16 code,\n"
                 "# u16 glyph-id} x6, low halfword = ASCII) via the clean atlas\n"
                 "# 0x0880C57C (P = base + 36*code, tile row r = glyph row r+2,\n"
                 "# glyph pixels 0-5 at nibbles 1-6, tones +6). Generated by\n"
                 "# tools/mk_pillunshear_cave.py.\n")
        fh.write("%d\t%s\t%s\n" % (HOOK - BASE, base_bytes[HOOK - BASE:HOOK - BASE + 4].hex(), hook.hex()))
        fh.write("%d\t%s\t%s\n" % (CAVE - BASE, base_bytes[CAVE - BASE:CAVE - BASE + len(cave)].hex(), cave.hex()))
    print("wrote", tsv_path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
