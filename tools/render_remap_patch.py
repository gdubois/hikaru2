#!/usr/bin/env python3
"""render_remap_patch.py - run 15: the render-time remap, IN PLACE at the printer's
measure + render code-read sites (user ruling 2026-12-14; supersedes the retired
producer-dispatch hook of tools/name_remap_patch.py / pass-139/140/141).

USER RULING: the name surface remaps its full-width latin/digit/symbol codes to their
ASCII equivalents at RENDER time, so latin names render in exactly the body narrow font
(w=6, h=12, A094(5) narrow carrier); kana codes have no mapping and stay wide (accepted
residual). The save file keeps full-width codes (the remap touches render-side queue
scratch only; commit/save read the input buffer, never the queue).

ENCODING POISON (run 15 discovery, retires the "structural window poison" reading of
runs 13-15 and casts doubt on the pass-140/141 hook verdicts): keystone KS_MODE_THUMB
emits the WINDOW bl as a 32-bit Thumb-2 BL (f3b1 d4d9) and the old t2 helper used
movw/movt - BOTH are ARMv6T2+ and the GBA ARM7TDMI executes only Thumb-1. Every
measure-patched variant (noop / noop-space / passthrough / pat) therefore derailed the
measure loop on the first glyph, identically, regardless of helper semantics: that was
the "poison", not the window placement. All branches here are hand-encoded Thumb-1
(bl_pair below, validated against the ROM's own bl 0x40D52 -> 0x0800A094 = c9f7 9ff9);
the helper is pure Thumb-1 (ldrb literals, no movw/movt).

CAVE REACHABILITY: a Thumb-1 bl reaches only +/-8 MB, so the cave must sit at file
offset <= ~0x840D0F relative to the 0x40D10 window; the old tail cave at 0x0FF26C6
(~16 MB away) is unreachable by ANY branch from the code and is what forced keystone
into the illegal T2 encoding. find_cave below scans [0x100000, 0x840000); the default
landing 0x01BDA04 (842-byte all-zero run) carries zero 4/2-aligned pointer references
into its span (verified run 15).

SITES (run 6-10 pins):
  measure pass 0x08040CBC (caller 0x42E8E): loop head 0x40D06; code16 read 0x40D0E
    ldrh r0,[r7] (r7 = queue entry, record+4+idx*4); space special-case cmp 0x8140 /
    cmp 0x20 -> 0x40D86; wide/narrow branch cmp #0xFF / bls 0x40D48 at 0x40D1A.
    Wide path re-reads the queue at 0x40D2E (bsearch), narrow at 0x40D5A (36*code).
  render pass 0x08041100 (caller 0x42EAE): loop head 0x41212; code16 read 0x4121A
    ldrh r0,[r5] (r5 = queue entry, record+0xC+idx*4); space cmp 0x8140 (r10) /
    cmp 0x20 -> 0x41224; branch cmp #0xFF / bls 0x41260 at 0x41238 (code re-read at
    0x41236); wide re-read 0x4124A (bsearch), narrow re-read 0x4126E ldrh r2,[r5].
  PATCH (14 B window at 0x40D10, 4 B at the render site):
    0x40D10  bl  remap_m            (replaces ldr r2,[pc,#0x30] + cmp r0,r2)
    0x40D14  cmp r0, #0x20          (post-remap 0x8140 == 0x20, one check suffices)
    0x40D16  beq 0x40D86            (space advance)
    0x40D18  cmp r0, #0xFF
    0x40D1A  bls 0x40D48            (narrow)
    0x40D1C  nop                    (fallthrough gap -> 0x40D1E wide; both original
                                     space beqs target 0x40D86, so the single post-
                                     remap cmp 0x20 covers 0x8140 and 0x20 alike)
    0x4121C  bl  remap_r            (replaces cmp r0,r10 + beq 0x41224; r10 dies;
                                     the 0x41220 cmp 0x20 / bne 0x41236 space test
                                     stays and now sees the remapped code)
  The render space-fallthrough (0x41224-0x41234) clobbers r0, so the original re-reads
    the queue at 0x41236 (ldrh r0,[r5]) - LEFT UNPATCHED: the helper's write-back to
    [r5] makes that re-read return the remapped code (measure likewise: wide re-read
    0x40D2E and narrow re-read 0x40D5A read [r7], write-backed; render wide 0x4124A /
    narrow 0x4126E read [r5], write-backed). No second patch needed.
  lr SAFETY: both functions return via pop {r1}; bx r1 (0x40DAE / 0x413E0), never bx lr;
    no lr read between the bl site and the next bl/epilogue (verified by disasm), so the
    helper's bl clobber of lr is inert. Helper clobbers only r0, r1, r2, lr: r1/r2 are
    dead across both windows (measure r1 last read 0x40CF8, re-set 0x40D8C; the original
    window clobbers r2 with the 0x8140 literal anyway; render r1/r2 re-set at every use).
  WRITE-BACK: the helper stores the (possibly remapped) code back to the queue entry it
    read ([r7] / [r5]), because the wide and narrow branches re-read the queue for the
    glyph index (0x40D2E/0x40D5A, 0x4124A/0x4126E). Unmapped codes write back unchanged
    (idempotent); the queue is render-side scratch refilled by the producer on dirty, so
    a stale write-back is re-remapped next frame. Save/commit never read the queue.
  TABLE: 78 mapped codes (tools/remap_table.py) as sorted (code16 LE, ascii8) pairs,
    linear-scanned by the helper. The mapped codes exist solely in the composer pools
    (name entry); dialogue is translated ASCII, kana stubs are unmapped (pair miss ->
    stay). A surface-class gate would need scene-object RE (forbidden) and run 13/14
    proved hook plumbing diverges; the value condition IS the de-facto name gate. The
    rank-record / file-select name fields emit the same full-width codes and so render
    narrow too - consistent with the ruling.

    python3 -X utf8 tools/render_remap_patch.py SCRATCH.GBA [--out OUT.GBA]
        [--dry-run] [--report]
"""
import argparse
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import remap_table  # noqa: E402

BASE = 0x08000000
CAVE_LO = 0x100000                 # reachable-cave scan window: bl reach is +/-8 MB
CAVE_HI = 0x840000
MEASURE_CPU = 0x08040D10           # file 0x00040D10, 14-byte window
RENDER_B_CPU = 0x0804121C          # file 0x0004121C, 4-byte window (cmp r0,r10 + beq)
MEASURE_OLD = bytes.fromhex("0c4a904237d0202835d0ff2814d9")
RENDER_B_OLD = bytes.fromhex("504501d0")
SPACE_M_CPU = 0x08040D86
NARROW_M_CPU = 0x08040D48
HELP_LEN = 36                      # 13 halfwords + 2 pad + 2 literal words, Thumb-1


def bl_pair(addr, tgt):
    """Hand-encoded Thumb-1 bl (keystone emits an illegal 32-bit T2 bl here).
    Validated against the ROM's own bl at 0x40D52 -> 0x0800A094 == c9f7 9ff9."""
    imm = tgt - (addr + 4)
    assert -(1 << 22) <= imm < (1 << 22), "bl out of Thumb-1 range: %#x" % imm
    s = 1 if imm < 0 else 0
    u = imm & 0x7FFFFF
    hw1 = 0xF000 | (s << 10) | ((u >> 12) & 0x3FF)
    hw2 = 0xF800 | ((u >> 1) & 0x7FF)   # BL T1 second hw: fixed 11111 prefix, imm11
    return struct.pack("<HH", hw1, hw2)


assert bl_pair(0x40D52, 0x0000A094) == bytes.fromhex("c9f79ff9"), "bl encoder broken"


def find_cave(data, need):
    i = CAVE_LO
    run = 0
    while i < CAVE_HI:
        if data[i] == 0:
            if run == 0:
                start = i
            run += 1
        else:
            if run >= need:
                return start
            run = 0
        i += 1
    raise SystemExit("no all-zero cave >= 0x%X in [%#x,%#x)" % (need, CAVE_LO, CAVE_HI))


def helper(pairs, end, store, ph=False):
    """Pure Thumb-1 linear scan: r0 = code in; on pair hit r0 = ascii; write-back to
    [store] (strh); ph = passthrough (bare bx lr). 13 halfwords + 2 literals."""
    if ph:
        return struct.pack("<H", 0x4770)
    strh = (0x8000 | (int(store[1]) << 3)) if store else 0x46C0
    hw = [          0x4A06,              # ldr r2, [pc, #0x18]  -> pairs (imm8*4: +28)
          0x4B07,              # ldr r3, [pc, #0x1C]  -> end (imm8*4: +32)
          0x8811,              # loop: ldrh r1, [r2]
          0x4281,              # cmp r1, r0
          0xD004,              # beq found
          0x131A,              # adds r2, #3
          0x429A,              # cmp r2, r3
          0xD8FA,              # blo loop
          strh,                # unmapped fallthrough: strh r0,[store] / nop
          0x4770,              # bx lr
          0x7890,              # found: ldrb r0, [r2, #2]
          strh,                # strh r0,[store]
          0x4770]              # bx lr
    return struct.pack("<13H", *hw) + b"\x00\x00" + struct.pack("<2I", pairs, end)


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scratch")
    ap.add_argument("--out")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--noop", action="store_true",
                    help="empty pair table: sites+write-back run, codes never remap")
    ap.add_argument("--only", default="mr",
                    help="comma list of patch sites to apply: m=measure, r=render")
    ap.add_argument("--space", type=lambda x: int(x, 0), default=SPACE_M_CPU,
                    help="measure space-advance target")
    ap.add_argument("--nowb", action="store_true",
                    help="measure helper: no queue write-back (remap local only)")
    ap.add_argument("--ph", action="store_true",
                    help="passthrough helpers: bare bx lr (structural-window test)")
    args = ap.parse_args()

    data = bytearray(open(args.scratch, "rb").read())

    # pairs: sorted (code16 LE, ascii8) over the mapped composer-pool codes
    rom = open("rom/Hikaru no Go 2 (Japan).gba", "rb").read()
    pairs = []
    for _mode, _name, addr in remap_table.POOLS:
        for c in remap_table.read_pool(rom, addr, remap_table.POOL_ENTRIES):
            a = remap_table.remap_one(c)
            if a is not None:
                pairs.append((c, a))
    pairs.sort()
    blob = b"".join(struct.pack("<HB", c, a) for c, a in pairs)
    if args.noop:
        blob = b""
    ks = None  # keystone no longer used: every instruction here is hand Thumb-1

    hm = helper(0, 0, None if args.nowb else "r7", args.ph)
    hr = helper(0, 0, "r5", args.ph)
    cave = find_cave(data, len(hm) + len(hr) + len(blob))
    pairs_cpu = BASE + cave + len(hm) + len(hr)
    end_cpu = pairs_cpu + len(blob)
    hm = helper(pairs_cpu, end_cpu, None if args.nowb else "r7", args.ph)
    hr = helper(pairs_cpu, end_cpu, "r5", args.ph)
    assert len(hm) % 2 == 0 and len(hr) % 2 == 0, (len(hm), len(hr))

    bl_m = bl_pair(MEASURE_CPU, BASE + cave)
    bl_r = bl_pair(RENDER_B_CPU, BASE + cave + len(hm))
    # short-range window branches: hand Thumb-1 (beq cond 0000 -> 0xD000, bls cond
    # 1001 -> 0xD900), imm8 = (target - (instr+4)) / 2 over +/-512 B
    beq_s = struct.pack("<H", 0xD000 | (((args.space - (MEASURE_CPU + 0xA)) // 2) & 0xFF))
    bls_n = struct.pack("<H", 0xD900 | (((NARROW_M_CPU - (MEASURE_CPU + 0xE)) // 2) & 0xFF))
    new_m = bl_m + bytes.fromhex("2028") + beq_s + bytes.fromhex("ff28") + bls_n \
        + bytes.fromhex("c046")
    assert len(new_m) == len(MEASURE_OLD) == 14

    rows = [
        (0x00040D10, MEASURE_OLD, new_m, "measure code-read 0x08040D10: bl remap_m + "
                                         "space/narrow checks (nop gap)"),
        (0x0004121C, RENDER_B_OLD, bl_r, "render code-read 0x0804121C: bl remap_r "
                                         "(replaces cmp r0,r10 + beq; 0x41236 re-read "
                                         "left unpatched - write-back covers it)"),
        (cave, b"\x00" * (len(hm) + len(hr)), hm + hr,
         "remap_m helper (%s) + remap_r (store [r5])" % ("nop" if args.nowb else "store [r7]")),
        (cave + len(hm) + len(hr), b"\x00" * len(blob), blob,
         "code16/ascii pair table, %d codes mapped" % (len(pairs) if not args.noop else 0)),
    ]
    keep = set(args.only)
    rows = [row for row in rows
            if not (row[0] == 0x00040D10 and "m" not in keep)
            and not (row[0] == 0x0004121C and "r" not in keep)]
    for off, old, new, _why in rows:
        at = bytes(data[off:off + len(old)])
        if off in (0x40D10, 0x4121C):
            assert at == old, "drift at %#x: rom holds %s want %s" % (off, at.hex(), old.hex())
        else:
            assert at == old, "cave not free at %#x" % off

    if args.report or args.dry_run:
        print("cave 0x%08X (file 0x%07X), pairs 0x%08X, %d codes mapped" %
              (BASE + cave, cave, pairs_cpu, len(pairs) if not args.noop else 0))
        for off, old, new, why in rows:
            print("file 0x%07X  %-46s old %s -> new %s" % (off, why, old.hex(), new.hex()))

    if args.dry_run:
        return
    out = args.out or args.scratch
    for off, _old, new, _why in rows:
        data[off:off + len(new)] = new
    open(out, "wb").write(data)
    print("wrote %s (cave 0x%07X, %d codes mapped)" %
          (out, cave, len(pairs) if not args.noop else 0))


if __name__ == "__main__":
    main()