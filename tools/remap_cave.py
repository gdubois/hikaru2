#!/usr/bin/env python3
"""remap_cave.py - run 17 STEP 0/1 probe: build the value-conditional-length copy helper
as a free-space cave and swap the TWO composer copy-call BL targets onto it.

BANNER (run 17 verdict, pass-144): the cave's 1-byte-per-mapped-code copy is
DEAD - the caller's DST stride is hardcoded cursor*2 (lsls #1), so a 1-byte
write leaves the odd-offset slot byte 0x00 and the producer's NUL-terminated
byte-string parse (0x40E90-0x40FB8, predicate 0x43280) reads it as terminator
-> the name truncates to one glyph (run 16's on-screen result). The room
audit, the ABI analysis and the BL-target-swap mechanics below stand; the
copy-length behavior does not. A real fix needs a variable stride (byte-offset
counter, +1 mapped / +2 kana) or a queue-level code16 remap.

Why this site (run-17 STEP 0 room audit, disasm evidence):
  * helper 0x0800A460 is a GENERIC memcpy(dst=r3, src=r1, len=r2): callerscan = 70 BL
    sites ROM-wide -> editing the helper body is a global scope violation.
  * caller tail (hira) 0x36FD4-0x36FDC: `adds r1,r1,r2 / movs r2,#2 / bl 0xa460 /
    b 0x37008` + ONE dead halfword at 0x36FDE -> no insertion room for a conditional.
  * caller tail (kata/alnum) 0x36FFC-0x37006: `lsls r1,#1 / ldr r2,[pc] / adds r1,r1,r2 /
    movs r2,#2 / bl 0xa460` -> ZERO dead halfwords.
  * => the only in-place form that needs NO extra room is a BL TARGET SWAP at both call
    sites: the cave helper replicates the original ABI exactly (in r1=src, r3=dst, r2=len;
    clobbers r0/r1/r3 like the loop helper; r4-r7/lr/sp preserved by push/pop; the
    post-call code at 0x37008 only reads r6/r0).
  * run 15's cave-bl precedent: its measure-window no-op is now explained by chain
    topology (measure reads the queue but the pill path does not), NOT by the cave bl
    failing to execute -> a register-faithful bl swap is the viable hook form.

Cave behavior per press: b0=[src], code=(b0<<8)|[src+1] (big-endian SJIS); if code is in
the run-11 remap set (bitmap over 0x8140..0x8443) copy ONE byte (the ASCII-equivalent
glyph byte b0 stays a 1-byte glyph for the byte-string parser); else fall through to the
original helper with len=2 (wide glyph, 2 bytes). The slot string therefore holds
1-byte-per-press entries for mapped codes - exactly what the parser/producer/field
consumer expects - and the save keeps whatever the slot holds.

Emits work/nameremap/run17_pokes.tsv (off/old/new) for tools/applypoke.py. NEVER writes
patches/ or a stage TSV; never runs build.py.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools"))
from keystone import Ks, KS_ARCH_ARM, KS_MODE_THUMB  # noqa: E402

BASE = "rom/Hikaru no Go 2 (Japan).gba"
POOLS = [("hiragana", 0x086880B4), ("katakana", 0x08688178), ("alnum", 0x0868823C)]
WIN_LO, WIN_HI = 0x8140, 0x84FF   # table window (pass-139 pin: 78 codes inside)
CAVE_OFF = 0x0E2246C            # freespace.py: 7776 free bytes at this file offset
CAVE_VA = 0x08000000 + CAVE_OFF
STUB_OFF = 0x1BDA04             # only free run within +/-2MB of the sites (842 B):
STUB_VA = 0x08000000 + STUB_OFF  # Thumb BL reaches +/-2MB; the cave is 14 MB away, so
#   the site bl targets the stub and the stub bx's to the cave (movw/movt, 6 bytes).
HELPER_VA = 0x0800A460
SITES = [0x08036FD8, 0x08037004]  # hira tail bl, kata/alnum tail bl
OUT = "work/nameremap/run17_pokes.tsv"


def mapped_set(rom):
    """The PINNED run-11 table (tools/remap_table.py, pass-139: 78 codes) is the single
    source of truth - remap_cave must not re-derive the rule (a local re-derivation picked
    up 0x8160/0x817C which the pinned table excludes)."""
    import remap_table as rt
    out = {}
    for _pool in rt.POOLS:
        addr = _pool[2]
        for code in rt.read_pool(rom, addr, rt.POOL_ENTRIES):
            a = rt.remap_one(code)
            if a is not None:
                out[code] = a
    return out


# Hook semantics (run 17, from the run-16 pins): the two composer-fill bl sites call
# helper 0x0800A460 = byte copy(dst=r0, src=r1, len=r2) with len=2 = the code16 pair of
# the pool entry being filled into the name queue. The hook intercepts: if the code is in
# the pinned remap table (full-width latin/digit/symbol), it writes the REPLACEMENT code16
# pair 0x00,ascii itself (the printer's narrow path fires on code <= 0xFF) and returns;
# otherwise it tail-jumps to the original helper with the original registers restored.
# The caller ignores the helper return value (counter lives in scene+0x18), so returning
# early is safe.
#
# Pure Thumb-1 (16-bit) only: keystone's THUMB mode is Thumb-2-unified and would emit
# wide subs/ldr-literal/bl for imm>255 / far targets. The table pointer is a movw/movt
# pair (any ROM address); the far call to the original helper is a pop-then-bx chain
# (len and dst stash on the stack so the address build can use r0/r2 as scratch).
#
# Table: 78 pinned pairs (code16 LE + ascii byte, stride 3), linear scan; unmapped codes
# (kana etc.) never match and fall to .wide. The site bl cannot reach the cave directly
# (+/-2MB BL limit), so both sites bl a 6-byte stub at STUB_OFF that bx's to CAVE_VA.
CODE = """
push {r4, r5, lr}
push {r2}
push {r0}
mov r4, r0
mov r5, r1
ldrh r0, [r5]
movs r2, #78
movw r1, #TABLE_LO
movt r1, #TABLE_HI
.scan:
ldrh r3, [r1]
cmp r3, r0
beq .found
adds r1, #3
subs r2, #1
bne .scan
b .wide
.found:
ldrb r0, [r1, #2]
movs r1, #0
strb r1, [r4]
strb r0, [r4, #1]
pop {r2}
pop {r2}
pop {r4, r5, pc}
.wide:
movs r3, #0x08
lsls r3, #24
movs r2, #0xA4
lsls r2, #8
adds r3, r2
adds r3, #0x60
adds r3, #1
ldr r0, [sp], #4
ldr r2, [sp], #4
mov r1, r5
pop {r4, r5, lr}
bx r3
"""
STUB = """
movw r3, #CAVE_LO
movt r3, #CAVE_HI
bx r3
"""


def build(rom):
    ks = Ks(KS_ARCH_ARM, KS_MODE_THUMB)
    mset = mapped_set(rom)
    assert len(mset) == 78, len(mset)
    table_off = CAVE_OFF + 128
    table_va = 0x08000000 + table_off
    src = (CODE.replace("TABLE_LO", hex(table_va & 0xFFFF))
                .replace("TABLE_HI", hex((table_va >> 16) & 0xFFFF)))
    src = "\n".join(ln.split("@")[0] for ln in src.splitlines())
    enc, _ = ks.asm(src, addr=CAVE_VA)
    code = bytes(enc)
    table = bytearray()
    for code_ in sorted(mset):
        table += code_.to_bytes(2, "little") + bytes([mset[code_]])
    assert len(table) == 78 * 3
    pad = table_off - CAVE_OFF - len(code)
    assert 0 <= pad <= 120, pad
    blob = code + bytes(pad) + bytes(table)
    stub_src = (STUB.replace("CAVE_LO", hex(CAVE_VA & 0xFFFF))
                    .replace("CAVE_HI", hex((CAVE_VA >> 16) & 0xFFFF)))
    stub_src = "\n".join(ln.split("@")[0] for ln in stub_src.splitlines())
    enc, _ = ks.asm(stub_src, addr=STUB_VA)
    stub = bytes(enc)
    assert len(stub) <= 842
    for site in SITES:
        assert abs(STUB_VA - (site + 4)) < 0x200000, hex(site)  # Thumb BL reach
    return blob, mset, code, stub


def bl_at(ks, site_va, target_va):
    enc, _ = ks.asm("bl %s" % hex(target_va), addr=site_va)
    return bytes(enc)


def main():
    rom = bytearray(open(BASE, "rb").read())
    blob, mset, code, stub = build(rom)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    rows = []
    cur = rom[CAVE_OFF:CAVE_OFF + len(blob)]
    rows.append(("%07x" % CAVE_OFF, cur.hex(), blob.hex()))
    cur = rom[STUB_OFF:STUB_OFF + len(stub)]
    rows.append(("%07x" % STUB_OFF, cur.hex(), stub.hex()))
    ks = Ks(KS_ARCH_ARM, KS_MODE_THUMB)
    for site in SITES:
        off = site - 0x08000000
        new = bl_at(ks, site, STUB_VA)
        rows.append(("%07x" % off, rom[off:off + len(new)].hex(), new.hex()))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("# run 17 conditional-length copy: cave bl swap (NOT SHIPPED until proof)\n")
        for off, old, new in rows:
            f.write("%s %s %s\n" % (off, old, new))
    print("mapped codes: %d over window 0x%04X..0x%04X" % (len(mset), WIN_LO, WIN_HI))
    print("cave: VA %08X file %07X, code %d B, blob %d B" % (CAVE_VA, CAVE_OFF, len(code), len(blob)))
    for off, old, new in rows:
        print("  poke %s: %s -> %s" % (off, old, new))
    print("rows -> %s" % OUT)


if __name__ == "__main__":
    main()