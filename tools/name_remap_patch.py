#!/usr/bin/env python3
"""name_remap_patch.py - run 11 STEP 3: build + apply the render-time remap patch.

USER RULING (2026-12-14): the player-name pill renders full-width wide art because every
composer pool emits only SJIS > 0xFF codes. Fix = RENDER-TIME REMAP: remap the name
surface's full-width latin/digit/symbol codes (tools/remap_table.py) to their ASCII
equivalents at render, so the printer's code-driven render pass takes the NARROW path
(w=6, h=12, A094(5) narrow carrier) - exactly the body narrow font. Kana codes have no
mapping and stay wide (accepted residual). The save file keeps full-width codes.

PATCH SITE (pass-139 STEP 2 pin, re-verified here):
  The printer-family producer 0x08040DF0 is dispatched ONLY for type==1 objects by the
  print-object dispatcher at 0x08043234:
      0x804323c ldr r0,[r0]      ; r0 = obj[0] = TYPE
      0x804323e cmp r0,#1 / beq 0x8043252
      0x8043252 adds r0,r2,#0    ; r0 = obj[4] = record
      0x8043254 bl  0x8040df0    ; producer(record)   <-- replaced with `bl trampoline`
  The producer fills the {code16,x8,y8} stride-4 queue at record+4 (count = record[0]) and
  returns 1 on success / 0 on early-exit. The measure pass (0x40CBC) and render pass
  (0x41100/0x411E0) later read code16 = u16[entry] from that SAME queue, so remapping the
  queue at the producer makes BOTH the pitch (measure) and the glyph (render) read the
  remapped code - consistent advance + glyph. The queue is render-side scratch; the save
  buffer keeps full-width codes.

GATE (two independent legs make the remap name-scoped):
  1. Site: the hook is on the type==1 producer dispatch. Only type==1 objects reach it.
  2. Value: the trampoline remaps ONLY the 78 full-width latin/digit/symbol codes (the
     table); every other code (kana, icons, already-ASCII) is left untouched.

TRAMPOLINE (free-space cave, tools/freespace.py tail): preserves r4-r8 + lr, calls the
original producer, guards on its return (skip remap if 0), then walks the queue remapping
each in-range code via the static table. Preserves the producer's r0 return across the
loop (the dispatcher propagates it). Assembled with keystone (Thumb-1); bytes verified
with capstone.

    python3 -X utf8 tools/name_remap_patch.py SCRATCH.GBA [--out OUT.GBA]
        [--cave 0x0FC0000] [--dry-run] [--report]
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
from keystone import Ks, KS_ARCH_ARM, KS_MODE_THUMB  # noqa: E402
import remap_table  # noqa: E402

BASE = 0x08000000
HOOK_FILE_OFF = 0x43254                      # `bl 0x40df0` (type==1 producer dispatch)
HOOK_EXPECT = bytes.fromhex("fdf7ccfd")      # bl 0x08040df0 as assembled at 0x08043254
PRODUCER_CPU = 0x08040DF0
TABLE_SIZE_CODES = 0x8443 - 0x8140 + 1       # 0x304 = 772 entries (code - 0x8140 index)
TABLE_OFF_IN_CAVE = 0x100                    # table placed cave+0x100 (trampoline < 0x100 B)
SCAN_BASE = 0x0FB4488   # JP game data ends 0x0FB4487; the text overlay relocates English text
                        # into the tail, so auto-find scans up from here for a free (all-zero) cave.

# run-13 fix: the queue walk is guarded against cnt==0. The producer writes
# record+0 = 0 when it fills no entries (empty/committed buffer) and still returns
# 1; the old do-while (subs r5,#1 / bne) then underflowed 0 -> 0xFFFFFFFF and walked
# ~4G entries past the queue - reading (no-op control) or writing remapped codes
# (patched) far out of bounds. That walk overrun is the no-op scene break and the
# blank-pill cause. cmp/beq (Thumb-1, ARMv4T-safe) skips the walk when cnt==0.
TRAMP = """
    push {r4, r5, r6, r7, r8, lr}
    mov r4, r0
    bl @PRODUCER@
    cmp r0, #0
    beq .Ldone
    push {r0}
    ldr r5, [r4]
    cmp r5, #0
    beq .Lpop
    add r4, #4
    ldr r6, .Ltable
    ldr r7, .Lbase
    ldr r8, .Lsize
.Lloop:
    ldrh r0, [r4]
    subs r1, r0, r7
    cmp r1, r8
    bhs .Lnext
    lsls r2, r1, #1
    add r2, r6
    ldrh r1, [r2]
    cmp r1, #0
    beq .Lnext
    strh r1, [r4]
.Lnext:
    adds r4, #4
    subs r5, #1
    bne .Lloop
.Lpop:
    pop {r0}
.Ldone:
    pop {r4, r5, r6, r7, r8, pc}
    .align 2
.Ltable:
    .word @TABLE@
.Lbase:
    .word 0x8140
.Lsize:
    .word @SIZE@
"""


def build_map(rom):
    """sjis code -> ascii code, from the composer pools in THIS rom."""
    mapping = {}
    for _mode, _name, addr in remap_table.POOLS:
        for c in remap_table.read_pool(rom, addr, remap_table.POOL_ENTRIES):
            a = remap_table.remap_one(c)
            if a is not None:
                mapping[c] = a
    return mapping


def build_table_bytes(mapping):
    tbl = bytearray(TABLE_SIZE_CODES * 2)
    for c, a in mapping.items():
        idx = c - 0x8140
        if 0 <= idx < TABLE_SIZE_CODES:
            tbl[idx * 2] = a & 0xFF
            tbl[idx * 2 + 1] = (a >> 8) & 0xFF
    return bytes(tbl)


def find_cave(rom, need, margin=0x200):
    """First 4-aligned offset >= SCAN_BASE whose [off, off+need+margin) run is all zero."""
    n = len(rom)
    target = need + margin
    off = (SCAN_BASE + 3) & ~3
    while off + target <= n:
        if not any(rom[off:off + target]):
            return off
        off += 4
    raise AssertionError("no free cave >= 0x%07x for %d bytes" % (SCAN_BASE, target))


def assemble(cave_cpu, table_cpu):
    ks = Ks(KS_ARCH_ARM, KS_MODE_THUMB)
    src = (TRAMP.replace("@PRODUCER@", "0x%08x" % PRODUCER_CPU)
               .replace("@TABLE@", "0x%08x" % table_cpu)
               .replace("@SIZE@", "0x%x" % TABLE_SIZE_CODES))
    enc, _ = ks.asm(src, cave_cpu)
    return bytes(enc)


def assemble_hook(cave_cpu):
    ks = Ks(KS_ARCH_ARM, KS_MODE_THUMB)
    enc, _ = ks.asm("bl 0x%08x" % cave_cpu, BASE + HOOK_FILE_OFF)
    return bytes(enc)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rom")
    ap.add_argument("--out", default=None)
    ap.add_argument("--cave", default=None, type=lambda x: int(x, 0),
                    help="cave file offset (default: auto-find a free tail cave >= SCAN_BASE)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--report", action="store_true", help="print patch rows for the doc")
    a = ap.parse_args()

    rom = bytearray(open(a.rom, "rb").read())
    need = TABLE_OFF_IN_CAVE + TABLE_SIZE_CODES * 2
    cave = a.cave if a.cave is not None else find_cave(bytes(rom), need)
    cave_cpu = BASE + cave
    table_cpu = cave_cpu + TABLE_OFF_IN_CAVE

    # --- preconditions on the input ROM -------------------------------------
    site = bytes(rom[HOOK_FILE_OFF:HOOK_FILE_OFF + 4])
    assert site == HOOK_EXPECT, \
        "hook site 0x%07x holds %s, expected %s (bl 0x40df0)" % \
        (HOOK_FILE_OFF, site.hex(), HOOK_EXPECT.hex())
    need = TABLE_OFF_IN_CAVE + TABLE_SIZE_CODES * 2
    region = bytes(rom[cave:cave + need])
    assert all(b == 0 for b in region), \
        "cave 0x%07x..0x%07x not free (%d nonzero)" % (cave, cave + need,
                                                       sum(1 for b in region if b))

    mapping = build_map(bytes(rom))
    tbl = build_table_bytes(mapping)
    tramp = assemble(cave_cpu, table_cpu)
    assert len(tramp) < TABLE_OFF_IN_CAVE, \
        "trampoline %d bytes exceeds table offset %d" % (len(tramp), TABLE_OFF_IN_CAVE)
    hook = assemble_hook(cave_cpu)

    # capstone re-verification of the assembled bytes (branch targets)
    try:
        import capstone
        md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
        md.detail = True
        hb = next(iter(md.disasm(hook, BASE + HOOK_FILE_OFF)))
        assert hb.mnemonic == "bl" and int(hb.op_str, 16) == cave_cpu, \
            "hook bl decodes to %s %s" % (hb.mnemonic, hb.op_str)
        tb = next(iter(md.disasm(tramp[6:10], cave_cpu + 6)))
        assert tb.mnemonic == "bl" and int(tb.op_str, 16) == PRODUCER_CPU, \
            "trampoline bl decodes to %s %s" % (tb.mnemonic, tb.op_str)
    except ImportError:
        pass

    print("remap map: %d codes -> ASCII" % len(mapping))
    print("table: %d entries (0x%x bytes) at cave+0x%x = 0x%08x" %
          (TABLE_SIZE_CODES, len(tbl), TABLE_OFF_IN_CAVE, table_cpu))
    print("trampoline: %d bytes at 0x%08x" % (len(tramp), cave_cpu))
    print("hook: %s at file 0x%07x (CPU 0x%08x) -> bl 0x%08x" %
          (hook.hex(), HOOK_FILE_OFF, BASE + HOOK_FILE_OFF, cave_cpu))

    if a.report:
        print("\nPATCH ROWS (file offset, old, new):")
        print("%07x\t%s\t%s" % (HOOK_FILE_OFF, site.hex(), hook.hex()))
        print("%07x\t%s\t%s" % (cave, "00" * len(tramp), tramp.hex()))
        print("%07x\t%s\t%s" % (cave + TABLE_OFF_IN_CAVE, "00" * len(tbl), tbl.hex()))

    if a.dry_run:
        print("\n--dry-run: not written.")
        return 0

    out = a.out or a.rom
    rom[HOOK_FILE_OFF:HOOK_FILE_OFF + 4] = hook
    rom[cave:cave + len(tramp)] = tramp
    rom[cave + TABLE_OFF_IN_CAVE:cave + TABLE_OFF_IN_CAVE + len(tbl)] = tbl
    open(out, "wb").write(bytes(rom))
    print("\nwrote %s (%d bytes)" % (out, len(rom)))
    return 0


if __name__ == "__main__":
    sys.exit(main())