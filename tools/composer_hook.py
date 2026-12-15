#!/usr/bin/env python3
"""composer_hook.py - run 18 STEP 1/3: the variable-stride string-level remap at the
composer caller (pass-144's surviving form: "variable-stride free-space hook at the
composer caller 0x36F80").

Where the dead run-17 form (tools/remap_cave.py) wrote the replacement pair at the
stride-2 DST (= r6+6+cursor*2) - leaving a 0x00 gap byte the producer's NUL-terminated
parse reads as terminator (one-glyph truncation, run 16) - THIS form keeps the string a
true byte string: every press writes at the SCANNED end of the existing string, so a
mapped code takes 1 byte (ascii) and an unmapped code takes 2 (SJIS pair verbatim), and
the producer's own byte-offset x pitch math (asrs #1 at 0x40E8C/0x40FD6: x
propto byte_offset * pitch / 2) then gives 1-byte glyphs half the advance for free.
Buffer encoding changes -> new saves hold narrow codes; the 13-byte save field parse is
NUL-terminated and the producer's byte-string parse handles both lead styles, so old
WIDE saves still render (pass-144 ruling).

Mechanics reused from remap_cave.py (stand per pass-144): cave at CAVE_OFF, 6-byte
stub at STUB_OFF (site bl reaches only +/-2MB), site bl swap at the two composer-fill
bl sites (0x08036FD8 hira+kata shared tail, 0x08037004 alnum), stride-3 table
(code16 LE + ascii byte) from the PINNED remap_table.py derivation (78 codes; never
re-derive - remap_cave.py's warning stands).

Hook semantics (run 18): at the bl, r1 = resolved SRC (pool byte pair), r6 = scene
record, r0/r2 = DST/len (ignored: the stride-2 DST is exactly what is wrong for mixed
strings). The cave:
  1. scans the buffer at r6+6 for its terminator (0x00 or the 0x81 0xAB sentinel the
     producer stops at, 0x40E68-0x40E74) -> write ptr p and byte offset (cap 12);
  2. reads the code16 big-endian from SRC; linear-scans the table;
  3. mapped: strb ascii at p; unmapped: strb the SJIS pair verbatim at p;
  4. strb 0x00 at the new end (skipped past r6+17 so the overrun footprint on a
     clamped 7th press never exceeds the base memcpy's);
  5. restores r4/r5/r7/lr and returns. The caller's cursor += 1 tail (0x37008) is
     untouched: cursor stays a CHAR count; x positions derive from the string, not it.

--noop builds the same patch with an EMPTY table (every code takes the 2-byte verbatim
path at the scanned offset = cursor*2 for all-wide strings = base behavior) for the
pixel-identical regression gate BEFORE the real table is applied (runs 14/15 lesson).

    python3 -X utf8 tools/composer_hook.py --out work/nameremap/r18/scratch.gba [--noop]
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools"))
from keystone import Ks, KS_ARCH_ARM, KS_MODE_THUMB  # noqa: E402

import remap_cave as rc  # noqa: E402  (pinned constants + mapped_set)

BASE = rc.BASE
CAVE_VA = rc.CAVE_VA
STUB_VA = rc.STUB_VA
SITES = rc.SITES

CODE = """
push {r3, r4, r5, r7, lr}
movw r3, #0xA9DA
movt r3, #0x0202
cmp r3, r6
bne .foreign
mov r4, r1
ldrsb r5, [r6, #0x18]
movs r7, r5
cmp r7, #6
ble .walk
movs r7, #6
.walk:
adds r5, r6, #6
cmp r7, #0
beq .done
.step:
ldrb r0, [r5]
cmp r0, #0
beq .two
cmp r0, #0x80
bmi .one
ldrb r1, [r5, #1]
cmp r1, #0xAB
beq .two
.two:
adds r5, #2
subs r7, #1
bne .step
b .done
.one:
adds r5, #1
subs r7, #1
bne .step
.done:
ldrb r0, [r4]
lsls r0, #8
ldrb r1, [r4, #1]
orrs r0, r1
movs r2, #NPAIRS
movw r1, #TABLE_LO
movt r1, #TABLE_HI
.tbl:
ldrh r3, [r1]
cmp r3, r0
beq .found
adds r1, #3
subs r2, #1
bne .tbl
ldrb r3, [r4]
strb r3, [r5]
ldrb r3, [r4, #1]
strb r3, [r5, #1]
adds r5, #2
b .pop
.found:
ldrb r3, [r1, #2]
strb r3, [r5]
adds r5, #1
.pop:
pop {r3, r4, r5, r7, pc}
.foreign:
mov r4, r0
mov r5, r1
push {r2}
push {r0}
movw r12, #0xA461
movt r12, #0x0800
ldr r0, [sp], #4
ldr r2, [sp], #4
mov r1, r5
pop {r3, r4, r5, r7, lr}
bx r12
"""

STUB = """
movw r12, #CAVE_LO
movt r12, #CAVE_HI
bx r12
"""


def asm(ks, src):
    enc, _ = ks.asm(src)
    return bytes(enc)


def build(rom, noop=False):
    ks = Ks(KS_ARCH_ARM, KS_MODE_THUMB)
    pairs = sorted(rc.mapped_set(rom).items()) if not noop else []
    table = b"".join(c.to_bytes(2, "little") + bytes([a]) for c, a in pairs)
    code_src = CODE.replace("NPAIRS", str(len(pairs)))
    tbl_va = CAVE_VA + len(asm(ks, code_src.replace("TABLE_LO", "0")
                               .replace("TABLE_HI", "0")))
    code = asm(ks, code_src.replace("TABLE_LO", hex(tbl_va & 0xFFFF))
               .replace("TABLE_HI", hex(tbl_va >> 16)))
    stub = asm(ks, STUB.replace("CAVE_LO", hex((CAVE_VA & 0xFFFF) | 1))
               .replace("CAVE_HI", hex(CAVE_VA >> 16)))
    out = bytearray(rom)
    for off, blob, need in ((rc.CAVE_OFF, code + table, len(code) + len(table)),
                            (rc.STUB_OFF, stub, len(stub))):
        seg = rom[off:off + need]
        assert seg == seg[:1] * need, hex(off)  # freespace.py runs are zero-filled
        out[off:off + need] = blob
    for site in SITES:
        off = site - 0x08000000
        orig = bytes(rom[off:off + 4])
        assert orig[0] == 0xD3 or orig[0] == 0xF0, orig.hex()  # bl T3
        enc, _ = ks.asm("bl %s" % hex(STUB_VA), addr=site)
        out[off:off + 4] = bytes(enc)
    return out, len(pairs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--noop", action="store_true")
    args = ap.parse_args()
    rom = bytearray(open(BASE, "rb").read())
    out, npairs = build(rom, args.noop)
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    open(args.out, "wb").write(out)
    print("%s: %s, %d pairs, cave %s, stub %s" %
          (args.out, "NOOP" if args.noop else "REAL", npairs,
           hex(CAVE_VA), hex(STUB_VA)))


if __name__ == "__main__":
    main()