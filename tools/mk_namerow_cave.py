#!/usr/bin/env python3
"""pass 194: assemble the name-row glyph cave and emit patches/code_namerow.tsv.

The stager inner loop at 0x08042C06 (`str r0,[r2]` + `mov ip,r5`) is the sole
CPU writer of the name tile rows (pass 188); its pack+mask+tone synthesis
renders the broken glyph source (defect 2). This stage swaps a 32-bit bl into
a cave in the ROM's free tail (0x08FF2774). The cave replays the synthesis
from the glyph record (rec = [sp+0x28]) instead of the stager's running pack:

  row = r6 - 1;  g = r7*8 + row - gy          (gy = i16[rec+2])
  skip store when g < 0 or g >= h             (h  = i16[rec+6])
  P = u32[rec+8];  stride = (w+1)>>1          (w  = i16[rec+4])
  src_row = P + stride*g
  s44 = u32[sp+0x44];  K = min(w, 8-s44)
  v = 3*i16[rec+0x12] + 6                     (x = rec+0x12; v=6 on both routes)
  for k in 0..K-1: column j = s44+k, pixel p = k:
    byte = src_row + (k>>1); nibble = low on even p, high on odd
    if nibble: acc += (nibble + v) << 4*(s44+k)
  new = old + acc; store; ip = r5; return to 0x08042C0A.

The native gates tone on the running w (gate index == addend index k, pass
193); with v=6 every ink nibble lands at n+v <= 9 < 16, so source-nibble
gating and running-w gating agree and no carry crosses a nibble boundary -
the cave's single pass is bit-identical. Model verified 36/36 bit-exact
against work/p192/jp2_glyphsrc.log (tools/sim_chain.py; the pass-193
"residual families" were slot-regex artifacts - s44 always read 0).

Register contract: the hook is a bl inside the stager row loop. lr is dead
there (the row-loop epilogue returns via pop {r1}/bx r1 from the stack, and
the loop-exit path bl's before that). r0/r2/r3/r4 are scratch across the row
body; r5/r6/r7/r9/r10/ip survive untouched except r2 (dst, rebuilt as r5-4
at the store). r8 (the stager's tile base - set per outer glyph iteration at
0x08042B46, consumed by the tone loop at 0x08042BE0, and the inner back-edge
skips the re-setup) and r11/fp (the caller's frame pointer - the stager
prologue saves only {r4-r7, lr}) are LIVE at the hook: the cave spills them
to [sp-4]/[sp-8] at entry and restores them before the return. The first
pass-194 runtime proof hung the game exactly here (cave used r8/r11 as
scratch -> caller fp garbage -> PC in I/O space), so the spill is the
pass-177 clobber lesson extended by freeze triage. The cave never reads a
live r3: the source window comes from rec (P = u32[rec+8]).

TSV rows: (1) bl swap at 0x08042C06 over str r0,[r2]+mov ip,r5; (2) cave
bytes at 0x08FF2774 over the free run. Both rows drift-assert in build.py /
tools/gfx_scratch.py against the base ROM.
"""
import os
import re
import struct
import sys

import capstone
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tasm

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = 0x08FF2774   # free-tail cave base (51 KB free run, pass 192 survey)
HOOK = 0x08042C06   # str r0,[r2] + mov ip,r5 (4 bytes)
RET = 0x08042C0B    # thumb return into the stager loop after the store

CAVE_SRC = """\
BASE:
    ldr r0, [sp, #0x28]
    ldr r4, [sp, #0x44]
    subs sp, #4
    str r8, [sp]
    subs sp, #4
    str r11, [sp]
    ldrh r1, [r0, #2]
    ldrh r8, [r0, #4]
    ldrh r11, [r0, #6]
    ldr r3, [r0, #8]
    ldrh r0, [r0, #0x12]
    lsls r2, r7, #3
    adds r2, r6
    subs r2, #1
    subs r2, r1
    cmp r2, #0
    blt NOSTORE
    cmp r2, r11
    bge NOSTORE
    mov r1, r2
    mov r2, r0
    adds r0, r0, r0
    adds r0, r0, r2
    adds r0, #6
    movs r2, #8
    subs r2, r4
    cmp r8, r2
    bge K1
    mov r2, r8
K1:
    lsls r4, r4, #2
    lsls r2, r2, #2
    adds r11, r4, r2
    mov r2, r8
    adds r2, #1
    lsrs r2, #1
    muls r2, r1, r2
    adds r3, r3, r2
    movs lr, #0
B0:
    cmp r4, r11
    bge S0
    ldrb r2, [r3, #0]
    ands r2, #0xF
    cmp r2, #0
    beq S0
    adds r2, r2, r0
    lsls r2, r2, r4
    adds lr, r2
S0:
    adds r4, #4
B1:
    cmp r4, r11
    bge S1
    ldrb r2, [r3, #0]
    lsrs r2, #4
    cmp r2, #0
    beq S1
    adds r2, r2, r0
    lsls r2, r2, r4
    adds lr, r2
S1:
    adds r4, #4
B2:
    cmp r4, r11
    bge S2
    ldrb r2, [r3, #1]
    ands r2, #0xF
    cmp r2, #0
    beq S2
    adds r2, r2, r0
    lsls r2, r2, r4
    adds lr, r2
S2:
    adds r4, #4
B3:
    cmp r4, r11
    bge S3
    ldrb r2, [r3, #1]
    lsrs r2, #4
    cmp r2, #0
    beq S3
    adds r2, r2, r0
    lsls r2, r2, r4
    adds lr, r2
S3:
    adds r4, #4
B4:
    cmp r4, r11
    bge S4
    ldrb r2, [r3, #2]
    ands r2, #0xF
    cmp r2, #0
    beq S4
    adds r2, r2, r0
    lsls r2, r2, r4
    adds lr, r2
S4:
    adds r4, #4
B5:
    cmp r4, r11
    bge S5
    ldrb r2, [r3, #2]
    lsrs r2, #4
    cmp r2, #0
    beq S5
    adds r2, r2, r0
    lsls r2, r2, r4
    adds lr, r2
S5:
    adds r4, #4
B6:
    cmp r4, r11
    bge S6
    ldrb r2, [r3, #3]
    ands r2, #0xF
    cmp r2, #0
    beq S6
    adds r2, r2, r0
    lsls r2, r2, r4
    adds lr, r2
S6:
    adds r4, #4
B7:
    cmp r4, r11
    bge DONE
    ldrb r2, [r3, #3]
    lsrs r2, #4
    cmp r2, #0
    beq DONE
    adds r2, r2, r0
    lsls r2, r2, r4
    adds lr, r2
DONE:
    mov r2, r5
    subs r2, #4
    ldr r1, [r2]
    adds lr, r1
    str lr, [r2]
NOSTORE:
    ldr r11, [sp]
    adds sp, #4
    ldr r8, [sp]
    adds sp, #4
    mov ip, r5
    ldr lr, [pc, #TR]
    bx lr
TR:
    .word 0x08042C0B
"""


def bl_bytes(target, hook):
    """32-bit THUMB bl (the hook site is thumb code; keystone T3, capstone-
    verified below). mk_cave_tsv's hand formula was ARM-mode and wrong here."""
    enc, _ = tasm.KS.asm("bl %#x" % target, hook)
    return bytes(enc)


def main():
    rom_path = sys.argv[1] if len(sys.argv) > 1 else None
    src = [l for l in CAVE_SRC.splitlines() if l.strip()]

    # pool alignment: the .word must land 4-aligned (imm12 = bytes >> 2).
    labels = tasm._resolve(src, BASE)
    tr = labels["TR"]
    if tr % 4 != 0:
        # pad BEFORE the TR: label so the pool word itself is 4-aligned
        # (ldr-literal targets are always word-aligned).
        src = src[:-2] + ["    .byte 0"] * (tr % 4) + src[-2:]
        labels = tasm._resolve(src, BASE)
        tr = labels["TR"]
    assert tr % 4 == 0, tr

    data = tasm.assemble(src, BASE)
    end = BASE + len(data)
    assert end == tr + 4, (hex(end), hex(tr))

    # --- verify the assembled bytes ---
    cs = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    cs.detail = False
    insns = list(cs.disasm(data, BASE))
    pos = 0
    label_vals = set(labels.values())
    for i in insns:
        chunk = data[pos:pos + i.size]
        assert len(chunk) == i.size, ("TRUNCATED at", hex(i.address))
        pos += i.size
        m = i.mnemonic
        if m in ("bge", "blt", "beq", "bne", "b"):
            tgt = int(i.op_str.replace("#", ""), 16)
            assert tgt in label_vals, (i.address, i.op_str)
        if m == "ldr" and "[pc" in i.op_str:
            # decode imm12 from the halfword ourselves (capstone's op_str
            # rendering of the literal offset is not address-stable).
            hw = struct.unpack("<H", chunk[:2])[0]
            assert (hw >> 11) & 1 == 1, hex(hw)  # T3: bit 11 set
            imm = hw & 0xFFF
            base_pc = (i.address + 4) & ~3
            assert base_pc + imm * 4 == tr, (hex(i.address), hex(base_pc + imm * 4))
    assert pos == len(data), (pos, len(data))
    assert struct.unpack("<I", data[-4:])[0] == RET

    bl = bl_bytes(BASE, HOOK)
    assert len(bl) == 4, bl.hex()
    d = next(cs.disasm(bl, HOOK))
    assert d.mnemonic == "bl" and int(d.op_str.replace("#", ""), 16) == BASE, \
        (d.mnemonic, d.op_str)

    # --- drift asserts against a ROM image ---
    if rom_path:
        rom = open(rom_path, "rb").read()
        old_hook = rom[HOOK - 0x08000000:HOOK - 0x08000000 + 4]
        if old_hook.hex() != "1060ac46":
            raise SystemExit("hook site moved: %s" % old_hook.hex())
        off = BASE - 0x08000000
        old_cave = rom[off:off + len(data)]
        if any(b not in (0x00, 0xFF) for b in old_cave):
            raise SystemExit("cave base not in a free run: %s" % old_cave[:16].hex())
        rows = [
            ("# pass 194: name-row glyph cave - bl swap over the stager inner-loop\n"
             "#   additive store (0x08042C06) replaces pack+mask+tone synthesis with a\n"
             "#   clean source-window replay: g = r7*8 + r6 - 1 - gy, word = old + acc\n"
             "#   where acc adds (src nibble + v) << 4*(s44+k) for every ink nibble in\n"
             "#   the tile-row column window, v = 3*rec[0x12] + 6. Source window P =\n"
             "#   u32[rec+8] (rec = [sp+0x28]), never a live r3 read. Register contract:\n"
"#   r5/r6/r7/r9/r10/ip survive; dst rebuilt as r5-4; lr dead at the hook\n"
"#   (row-loop epilogue pops r1); r8/r11 spilled to [sp-4]/[sp-8] and\n"
"#   restored (r8 = stager tile base, r11 = caller fp). Model 36/36 bit-\n"
"#   exact vs work/p192/jp2_glyphsrc.log (tools/sim_chain.py).\n"),
            ("%d\t%s\t%s" % (HOOK - 0x08000000, old_hook.hex(), bl.hex())),
            ("%d\t%s\t%s" % (BASE - 0x08000000, old_cave.hex(), data.hex())),
        ]
    else:
        bl_hex = bl.hex()
        rows = None
    if rows:
        out = os.path.join(HERE, "..", "patches", "code_namerow.tsv")
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            f.write(rows[0])
            f.write(rows[1] + "\n")
            f.write(rows[2] + "\n")
        print("wrote %s: cave %d B at %#x (off %#x), bl %s" %
              (out, len(data), BASE, BASE - 0x08000000, bl.hex()))
    else:
        print("cave %d B at %#x, bl %s" % (len(data), BASE, bl.hex()))


if __name__ == "__main__":
    main()
