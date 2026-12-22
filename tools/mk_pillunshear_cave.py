#!/usr/bin/env python3
"""Drawer-hook synthesis cave for the name-entry pill (pass 217 + pair fix
+ stager-cracked rewrite).

Hook at 0x08007316 (SAD store, displaced `str r0,[r2]` + `movs r7,#0xC0`
replayed at the end). On row 0 with B == 0x020329B8 (the pill band), the
cave synthesizes the pill band tiles directly from the live name string:
6 {u16 code, u16 glyph-id} entries at 0x0202FFB8 (low halfword = ASCII).
Atlas slice P = 0x0880C57C + 36*code, 12 rows x 3 bytes, 2bpp nibbles.

The engine's own stager (cracked from native VRAM captures of typed names,
verified bit-exact on 18 glyphs) works as follows: glyph k writes into
tile pair [(1,3),(2,4),(5,6),(7,8),(9,10),(11,12)][k]; top tile row r
reads atlas row r-1, bottom tile row r reads atlas row r+7 (out of range
= blank); atlas bytes are read LOW nibble first, pixel n lands at local
x = 3-k+n with tone = nibble+6; a pixel landing at x<0 or x>=8 spills
into the neighbouring glyph's tile at x+8 / x-8. The cave replicates this
exactly. Spills run in a second pass after every glyph tile is stored:
writing a spill during the glyph's own row loop lets the neighbour's
later row store clobber it, and the spill read-modify-write must keep
the nibble it does not write (a second cave entry re-applies spills, so
they must be idempotent). The earlier cave used high-nibble-first order,
row r+2 and no shift, producing striped blobs instead of the narrow
glyphs.

The pill tilemap (base 0xF000 in the VRAM dump) pairs two tiles per glyph
position: row 3 cols 16-21 = tiles [1, 2, 5, 7, 9, 11] and row 4 =
[3, 4, 6, 8, 10, 12], so glyph k uses tiles (1,3), (2,4), (5,6), (7,8),
(9,10), (11,12): tile = 2k+1+j for k >= 2, k+1+2j for k < 2 (j = 0 top,
1 bottom). Data writes only; all registers preserved (.synth6 pushes/pops
r0-r2, r4-r7, lr; the cave pushes {r0-r7, lr}).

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
    movs r5, #6             ; countdown: k = 5..0 (spills land after the
.char_loop:                 ; neighbour tile's row stores)
    subs r5, r5, #1         ; r5 = k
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
    cmp r6, #0x57           ; W: flag bit 28 on P - W renders 4 px
    bne .have_p             ; (n=1..4), not 6: at pitch 7 a full-width
    movs r1, #1             ; W's diagonal strokes chain into a
    lsls r1, r1, #28        ; zigzag strip. Pitch/queue/cursor are
    adds r0, r0, r1         ; pitch-7 fixed, so narrow the glyph,
.have_p:                     ; not the advance.
    mov r6, r0              ; r6 = P (bit 28 set iff code == 'W')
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
    cmp r7, #0
    bne .bot_row
    cmp r2, #0
    beq .row_zero           ; top tile row 0 = atlas row -1 (blank)
    subs r3, r2, #1         ; atlas row a = r-1 (top)
    b .row_have
.bot_row:
    adds r3, r2, #7         ; atlas row a = r+7 (bottom)
    cmp r3, #12
    bhs .row_zero           ; a >= 12 (blank)
.row_have:
    push {r1}               ; save dest (src computation clobbers r1)
    movs r0, #3
    subs r0, r0, r5         ; shift s = 3-k
    lsls r1, r3, #1
    adds r1, r1, r3         ; 3a
    lsls r3, r6, #4
    lsrs r3, r3, #4         ; r3 = P with is-W flag bit cleared
    adds r1, r1, r3         ; src = P + 3a
    mov r3, r1
    bl .synth6              ; r3 = word (pixels at x = s+n, in-range only)
                            ; (synth6 reads the is-W flag from P in r6)
    pop {r1}                ; dest restored
    b .row_store
.row_zero:
    movs r3, #0             ; blank row
    lsls r0, r2, #2
    str r3, [r1, r0]
    b .next_row
.row_store:
    lsls r0, r2, #2
    str r3, [r1, r0]
    b .next_row             ; spills run in a second pass (all tiles stored
                            ; first: a spill written now would be clobbered
                            ; by the neighbour glyph's row store)
.next_row:
    adds r2, r2, #1
    cmp r2, #8
    blo .row_loop
    adds r7, r7, #1
    cmp r7, #2
    blo .tile_loop
    cmp r5, #0
    bne .char_loop
    ; spill pass: k=5 -> tile(9,j) x=6,7; k=4 -> tile(7,j) x=7;
    ; k=0 -> tile(2,j) x=0. Handlers return via .sp_done.
    movs r5, #5
.sp_kp:
    ldr r7, =0x0202FFB8
    lsls r0, r5, #2
    ldrh r6, [r7, r0]
    cmp r6, #0x20
    blo .sp_blank
    cmp r6, #0x7E
    bhi .sp_blank
    b .sp_have
.sp_blank:
    movs r6, #0x20
.sp_have:
    lsls r0, r6, #5
    lsls r1, r6, #2
    adds r0, r0, r1
    ldr r1, =0x0880C57C
    adds r0, r0, r1
    cmp r6, #0x57           ; same is-W flag as the main pass
    bne .sp_have_p
    movs r1, #1
    lsls r1, r1, #28
    adds r0, r0, r1
.sp_have_p:
    mov r6, r0              ; r6 = P (bit 28 set iff code == 'W')
    movs r7, #0             ; j
.sp_j:
    movs r2, #0             ; row r
.sp_r:
    cmp r7, #0
    bne .sp_bot
    cmp r2, #0
    beq .sp_next            ; top row 0: atlas row -1 (blank)
    b .sp_call
.sp_bot:
    cmp r2, #5
    bhs .sp_next            ; bottom row r+7 >= 12
.sp_call:
    cmp r5, #0
    beq .sp0
    cmp r5, #4
    beq .sp4
    b .sp5
.sp_next:
    adds r2, r2, #1
    cmp r2, #8
    blo .sp_r
    adds r7, r7, #1
    cmp r7, #2
    blo .sp_j
    cmp r5, #5
    beq .sp_to4
    cmp r5, #4
    beq .sp_to0
    b .restore
.sp_to4:
    subs r5, r5, #1         ; 5 -> 4
    b .sp_kp
.sp_to0:
    movs r5, #0
    b .sp_kp
.sp_done:
    b .sp_next
.restore:
    pop {r0-r7, pc}
.sp0:                       ; r6=P, r7=j, r2=row, r4=B; pixel 5 -> tile(1,j) x=0
    lsrs r0, r6, #28        ; W edge pixel: dropped (n=1..4 only)
    bne .sp_done
    cmp r7, #0
    bne .sp0b
    subs r3, r2, #1
    b .sp0a
.sp0b:
    adds r3, r2, #7
.sp0a:
    lsls r1, r3, #1
    adds r1, r1, r3
    lsls r3, r6, #4
    lsrs r3, r3, #4
    adds r1, r1, r3         ; src (flag bit cleared)
    ldrb r1, [r1, #2]       ; byte 2
    lsrs r1, r1, #4         ; pixel 5 = hi nibble
    beq .sp_done
    adds r1, r1, #6         ; tone
    lsls r3, r7, #1
    adds r3, r3, #2         ; tile = 2 + 2j
    lsls r3, r3, #5
    adds r3, r3, r4
    lsls r0, r2, #2
    adds r3, r3, r0         ; byte addr (x=0 -> byte 0)
    ldrb r0, [r3]
    lsrs r0, r0, #4
    lsls r0, r0, #4         ; keep HI nibble (write into lo)
    adds r0, r0, r1         ; lo = tone
    strb r0, [r3]
    b .sp_done
.sp4:                       ; pixel 0 -> tile(3,j) x=7 (byte 3, hi)
    lsrs r0, r6, #28        ; W edge pixel: dropped (n=1..4 only)
    bne .sp_done
    cmp r7, #0
    bne .sp4b
    subs r3, r2, #1
    b .sp4a
.sp4b:
    adds r3, r2, #7
.sp4a:
    lsls r1, r3, #1
    adds r1, r1, r3
    lsls r3, r6, #4
    lsrs r3, r3, #4
    adds r1, r1, r3         ; src (flag bit cleared)
    ldrb r1, [r1]           ; byte 0
    lsls r1, r1, #28
    lsrs r1, r1, #28        ; pixel 0 = lo nibble
    beq .sp_done
    adds r1, r1, #6         ; tone
    adds r3, r7, #7         ; tile = 7 + j
    lsls r3, r3, #5
    adds r3, r3, r4
    lsls r0, r2, #2
    adds r3, r3, r0
    adds r3, r3, #3         ; byte 3
    ldrb r0, [r3]
    lsls r0, r0, #28
    lsrs r0, r0, #28        ; keep lo nibble
    lsls r1, r1, #4
    adds r0, r0, r1         ; hi = tone
    strb r0, [r3]
    b .sp_done
.sp5:                       ; pixels 0,1 -> tile(4,j) x=6,7 (byte 3 lo,hi)
    lsrs r0, r6, #28        ; W: both edge pixels dropped (n=1..4 only;
    bne .sp_done            ; n=1 would land at x=-1 via main loop too)
    cmp r7, #0
    bne .sp5b
    subs r3, r2, #1
    b .sp5a
.sp5b:
    adds r3, r2, #7
.sp5a:
    lsls r1, r3, #1
    adds r1, r1, r3
    lsls r3, r6, #4
    lsrs r3, r3, #4
    adds r1, r1, r3         ; src (flag bit cleared)
    push {r1}               ; save src
    ldrb r0, [r1]           ; byte 0, lo = pixel 0
    lsls r0, r0, #28
    lsrs r0, r0, #28
    cmp r0, #0
    beq .sp5_1
    adds r0, r0, #6
    adds r3, r7, #7         ; tile = 9 + j (Thumb-1 imm cap 7)
    adds r3, r3, #2
    lsls r3, r3, #5
    adds r3, r3, r4
    lsls r1, r2, #2
    adds r3, r3, r1
    adds r3, r3, #3         ; byte 3
    ldrb r1, [r3]
    lsrs r1, r1, #4
    lsls r1, r1, #4         ; keep HI nibble (write into lo)
    adds r1, r1, r0         ; lo = tone
    strb r1, [r3]
.sp5_1:
    pop {r1}                ; src
    ldrb r0, [r1]           ; byte 0, hi = pixel 1
    lsrs r0, r0, #4
    cmp r0, #0
    beq .sp_done
    adds r0, r0, #6
    adds r3, r7, #7         ; tile = 9 + j (Thumb-1 imm cap 7)
    adds r3, r3, #2
    lsls r3, r3, #5
    adds r3, r3, r4
    lsls r1, r2, #2
    adds r3, r3, r1
    adds r3, r3, #3         ; byte 3
    ldrb r1, [r3]
    lsls r1, r1, #28
    lsrs r1, r1, #28        ; keep lo nibble
    lsls r0, r0, #4
    adds r1, r1, r0         ; hi = tone
    strb r1, [r3]
    b .sp_done
.synth6:                    ; r0 = shift s, r3 = src, r6 = P -> r3 = word
    push {r0-r2, r4-r7, lr} ; pixels n=0..5 at x = s+n, low nibble first,
    lsrs r2, r6, #28        ; is-W flag from P (before b2 clobbers r6)
    push {r2}               ; flag at [sp]; parity overwrites r2
    ldrb r4, [r3]           ; b0; tone = nibble+6; x outside 0..7 skipped
    ldrb r5, [r3, #1]       ; b1 (spills are handled by the caller)
    ldrb r6, [r3, #2]       ; b2
    movs r7, #0             ; word
    movs r1, #0             ; n
.n_loop:
    ldr r2, [sp]            ; is-W flag (parity overwrites r2 below)
    cmp r2, #0              ; is-W: skip edge pixels n=0 and n=5
    beq .parity
    cmp r1, #1
    blo .n_next
    cmp r1, #5
    beq .n_next
.parity:
    ; parity of n via shift pair (Thumb-1 has no tst-immediate)
    movs r2, r1
    lsls r2, r2, #31
    lsrs r2, r2, #31        ; r2 = n & 1
    bne .hi
    cmp r1, #2
    blo .b0e
    cmp r1, #4
    blo .b1e
    mov r2, r6              ; n=4 even -> b2
    b .nib_lo
.b0e:
    mov r2, r4              ; n=0 -> b0
    b .nib_lo
.b1e:
    mov r2, r5              ; n=2 -> b1
    b .nib_lo
.hi:
    cmp r1, #2
    blo .b0h
    cmp r1, #4
    blo .b1h
    mov r2, r6              ; n=5 -> b2
    b .nib_hi
.b0h:
    mov r2, r4              ; n=1 -> b0
    b .nib_hi
.b1h:
    mov r2, r5              ; n=3 -> b1
.nib_hi:
    lsrs r2, r2, #4         ; odd n: hi nibble
    b .nib
.nib_lo:
    lsls r2, r2, #28        ; even n: lo nibble (shift pair, no ands)
    lsrs r2, r2, #28
.nib:
    beq .n_next             ; nibble 0 -> transparent
    adds r3, r0, r1         ; x = s + n
    cmp r3, #8
    bhs .n_next             ; x >= 8 (or negative, as unsigned) -> spill
    adds r2, r2, #6         ; tone
    lsls r3, r3, #2         ; 4*x
    lsls r2, r2, r3
    adds r7, r7, r2
.n_next:
    adds r1, r1, #1
    cmp r1, #6
    blo .n_loop
    mov r3, r7
    pop {r2}                ; discard flag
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
        fh.write("# pass 217 + pair fix + stager-cracked rewrite: drawer-hook pill\n"
                 "# synthesis cave. Hook at the SAD store 0x08007316 (displaced\n"
                 "# str/movs replayed); cave at 0x081BDA04 in an 842 B unreferenced\n"
                 "# zero run (0x08FFxxxx caves do not execute here). On row 0 with\n"
                 "# B == 0x020329B8 the cave rewrites band tiles 1-12 (both rows of\n"
                 "# every glyph pair: (1,3),(2,4),(5,6),(7,8),(9,10),(11,12)) from\n"
                 "# the live name entries at 0x0202FFB8 ({u16 code, u16 glyph-id}\n"
                 "# x6, low halfword = ASCII) via the atlas 0x0880C57C\n"
                 "# (P = base + 36*code): top tile row r = atlas row r-1, bottom\n"
                 "# row r = atlas row r+7, low nibble first, pixel n at x = 3-k+n,\n"
                 "# tone = nibble+6, out-of-range pixels spill into the neighbour\n"
                 "# glyph's tile. Generated by tools/mk_pillunshear_cave.py.\n")
        fh.write("%d\t%s\t%s\n" % (HOOK - BASE, base_bytes[HOOK - BASE:HOOK - BASE + 4].hex(), hook.hex()))
        fh.write("%d\t%s\t%s\n" % (CAVE - BASE, base_bytes[CAVE - BASE:CAVE - BASE + len(cave)].hex(), cave.hex()))
    print("wrote", tsv_path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
