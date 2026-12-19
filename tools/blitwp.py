#!/usr/bin/env python3
"""blitwp.py - watchpoint probe that dumps the blit family's frame at every hit.

ramwp.py prints pc/lr/regs at a watchpoint hit; the glyph blit (ROM 0x726C, set
path 0x7358) keeps the values that matter for the narrow-name pins in its own
stack frame, not in registers: the src slice base ([sp+0x58]), the per-glyph
index ([sp+0x5c]-1), the +base remap literal ([sp+0x84] = rec[0x1E] of the
surface record), the wrapper's srcbuf arg ([sp+0x88]), the wrapper's saved lr
([sp+0x70] = the wrapper's caller) and the 64 remapped tile bytes (sp+0..63).
This probe arms the same mGBA watchpoint as ramwp and, at each hit whose pc is
in --pcs (default: the three DMA3 CNT stores - blit set 0x7404, blit clear
0x732C, blit2 0x7592), dumps that frame plus the source slice the glyph is
about to DMA.

  python3 -X utf8 tools/blitwp.py ROM --route ROUTE.txt \
      --from 1150 --frames 1290 [--addr 0x040000DC] [--type write] \
      [--pcs 0x7404,0x732C,0x7592] [--max 60]

Addresses are CPU addresses. The store that fires the trap is usually the
instruction just before the reported PC (the ARM PC is prefetched).
"""
import argparse
import collections
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools"))
from mgba_env import check_arm_window, ensure_env, parse_pokes, KEYS, plan_of  # noqa: E402  (boot seam + route grammar)
ensure_env()  # sys.path + the LD_PRELOAD re-exec; must precede the bindings
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB  # noqa: E402
from mgba import log as _log  # noqa: E402
import mgba.core  # noqa: E402
from mgba._pylib import ffi, lib  # noqa: E402

_log.silence()

NAMES = "r0 r1 r2 r3 r4 r5 r6 r7 r8 r9 sl fp ip".split()
TYPES = {"write": lib.WATCHPOINT_WRITE, "read": lib.WATCHPOINT_READ,
         "rw": lib.WATCHPOINT_RW, "change": lib.WATCHPOINT_WRITE_CHANGE}

# blit frame slots (0x726C: push 20 B + push 12 B + sub 0x64 = 0x84 of frame)
FRAME_WORDS = [
    (0x50, "arg1 rec0x16"), (0x54, "arg3 rec0x1A"), (0x58, "srcbase"),
    (0x5C, "i+1"), (0x60, "lastchunk"), (0x64, "sv-r5"), (0x68, "sv-r6"),
    (0x6C, "sv-r7"), (0x70, "wrapper-lr"), (0x74, "sv-r7c"), (0x78, "sv-r6c"),
    (0x7C, "sv-r5c"), (0x80, "sv-r4c"), (0x84, "BASE rec0x1E"), (0x88, "srcbuf arg"),
]

# F = ROM 0x49C4 (record-table tile uploader; own DMA loop at 0x4CCA, not blit1).
# Frame: push{r4-r7,lr} + push{r5-r7} + sub 0x22C -> saved regs at sp+0x238..0x254.
F_WORDS = [
    (0x9C, "arg0 P/rec"), (0xA0, "count/base"), (0xA4, "srcbase"),
    (0xA8, "arg1 f0"), (0xAC, "arg1 f1"), (0xB0, "arg2 f0"), (0xB4, "arg2 f1"),
    (0xB8, "ctr0"), (0xBC, "ctr1"), (0xC4, "dim0"), (0xC8, "dim1"), (0xCC, "dim2"),
    (0xD0, "flagbit"), (0xD4, "bufptr"), (0x238, "F-lr (caller)"),
    (0x248, "sv-r4"), (0x24C, "sv-r5"), (0x250, "sv-r6"), (0x254, "sv-r7"),
    (0x274, "stk274"), (0x278, "stk278"), (0x27C, "stk27C"),
]
F_PC = 0x4CCA


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--route", required=True)
    ap.add_argument("--frames", type=int, required=True)
    ap.add_argument("--from", dest="frm", type=int, default=0,
                    help="run this many frames before arming the watchpoint "
                         "(must be < --frames, the TOTAL run length, and inside the route plan)")
    ap.add_argument("--addr", type=lambda x: int(x, 0), default=0x040000DC,
                    help="watch address (default DMA3 CNT)")
    ap.add_argument("--range", help="ARM:LEN[:STEP] - one watchpoint every STEP (0x200)")
    ap.add_argument("--type", default="write", choices=sorted(TYPES))
    ap.add_argument("--pcs", default="0x7404,0x732E,0x7594,0x4CCA",
                    help="comma list of hit pcs that get the frame dump; other "
                         "hit pcs are counted only (per-frame DMA noise)")
    ap.add_argument("--max", type=int, default=60, help="detailed hits to print")
    ap.add_argument("--poke", action="append", default=[])
    a = ap.parse_args()
    check_arm_window(a.frm, a.frames, plan_of(a.route))

    rom = open(a.rom, "rb").read()
    dis = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    pcs = set(int(x, 0) for x in a.pcs.split(",") if x)
    core = mgba.core.load_path(a.rom)
    if core is None:
        raise SystemExit(f"mGBA could not load {a.rom}")
    core.reset()

    SEG = [("iwram", 0x03000000, core.memory.iwram), ("wram", 0x02000000, core.memory.wram),
           ("vram", 0x06000000, core.memory.vram), ("sram", 0x0E000000, core.memory.sram)]

    def rd(addr, n):
        for name, base, seg in SEG:
            if base <= addr < base + 0x100000:
                off = addr - base
                return bytes(seg.u8[off + i] for i in range(n))
        return None

    def u32(addr):
        b = rd(addr, 4)
        return int.from_bytes(b, "little") if b else None

    pokes = parse_pokes(a.poke)
    hits = [0]
    det = [0]
    per_pc = collections.Counter()
    per_lr = collections.Counter()

    def entered(dbg, reason, info):
        pc = core.cpu.pc & 0xFFFFFF
        lr = core.cpu.gprs[14] & 0xFFFFFF
        sp = core.cpu.gprs[13]  # full 32-bit: EWRAM stack lives at 0x0200xxxx
        per_pc[pc] += 1
        hits[0] += 1
        if pc not in pcs:
            return
        per_lr[(pc, lr)] += 1
        det[0] += 1
        if det[0] > a.max:
            return
        print("HIT %-3d f=%-6d pc=%06X lr=%06X sp=%08X addr=%08X acc=%d"
              % (det[0], core.frame_counter, pc, lr, sp, info.address,
                 info.type.wp.accessType), flush=True)
        print("      " + " ".join("%s=%08X" % (n, core.cpu.gprs[i])
                                  for i, n in enumerate(NAMES)), flush=True)
        if pc == F_PC:
            for off, lab in F_WORDS:
                v = u32(sp + off)
                print("      [sp+%03X] %-12s %s" % (off, lab, "%08X" % v if v is not None else "?"),
                      flush=True)
            srcb = u32(sp + 0xA4)
            if srcb:
                sl = rd(srcb, 64)
                print("      src@[sp+A4]=%08X:" % srcb, flush=True)
                if sl:
                    for base in range(0, 64, 16):
                        print("      src  %02X %s" % (base, " ".join("%02X" % b for b in sl[base:base + 16])),
                              flush=True)
                else:
                    print("      src  <unmapped>", flush=True)
        if pc != F_PC:
            for off, lab in FRAME_WORDS:
                v = u32(sp + off)
                print("      [sp+%02X] %-14s %s" % (off, lab, "%08X" % v if v is not None else "?"),
                      flush=True)
            buf = rd(sp, 64)
            if buf:
                for base in range(0, 64, 16):
                    print("      tile %02X %s" % (base, " ".join("%02X" % b for b in buf[base:base + 16])),
                          flush=True)
            srcb = u32(sp + 0x58)
            if srcb:
                i = (u32(sp + 0x5C) or 1) - 1
                sl = rd(srcb + i * 64, 64)
                print("      src[%08X]+%d*64:" % (srcb, i), flush=True)
                if sl:
                    for base in range(0, 64, 16):
                        print("      src  %02X %s" % (base, " ".join("%02X" % b for b in sl[base:base + 16])),
                              flush=True)
                else:
                    print("      src  <unmapped>", flush=True)

    cb = ffi.callback("void (struct mDebugger*, enum mDebuggerEntryReason,"
                      " struct mDebuggerEntryInfo*)", entered)

    dbg = ffi.new("struct mDebugger *")
    dbg.core = core._core
    dbg.type = lib.DEBUGGER_CUSTOM
    lib.mDebuggerAttach(dbg, core._core)
    dbg.entered = cb
    keep = []

    if a.range:
        parts = [int(x, 0) for x in a.range.split(":")]
        step = parts[2] if len(parts) > 2 else 0x200
        addrs = list(range(parts[0], parts[0] + parts[1], step))
    else:
        addrs = [a.addr]
    armed = [False]

    frame = 0
    for span, keys in plan_of(a.route):
        if frame >= a.frames:
            break
        mask = 0
        for k in keys.split("|"):
            if k in KEYS:
                mask |= 1 << getattr(core, KEYS[k])
        for _ in range(span):
            if frame >= a.frames:
                break
            if frame == a.frm and not armed[0]:
                for ad in addrs:
                    wp = ffi.new("struct mWatchpoint *")
                    wp.address = ad
                    wp.segment = -1
                    wp.type = TYPES[a.type]
                    wp.condition = ffi.NULL
                    dbg.platform.setWatchpoint(dbg.platform, wp)
                    keep.append(wp)
                armed[0] = True
                print("armed %d %s watchpoint(s) from 0x%08X at frame %d"
                      % (len(addrs), a.type, addrs[0], frame), flush=True)
            core.set_keys(raw=mask)
            core.run_frame()
            for f0, ad, val, w in pokes:
                if f0 == frame:
                    seg, off = next((s, ad - b) for _, b, s in SEG if b <= ad < b + 0x100000)
                    getattr(seg, "u%d" % (w * 8))[off // w] = val
                    print("poke %08X = %0*X at f=%d" % (ad, w * 2, val, frame), flush=True)
            frame += 1
        core.set_keys(raw=0)
    print("ran %d frames, %d hits (%s)" % (frame, hits[0], a.type))
    for pc, n in per_pc.most_common(12):
        ins = next(dis.disasm(rom[max(0, pc - 4):pc + 2], max(0, pc - 4)), None)
        print("  pc %06X x%-4d prev: %s" % (
            pc, n, "%s %s" % (ins.mnemonic, ins.op_str) if ins else "?"))
    for (pc, lr), n in per_lr.most_common(12):
        print("  pc %06X lr %06X x%d" % (pc, lr, n))


if __name__ == "__main__":
    main()