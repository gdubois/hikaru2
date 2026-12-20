#!/usr/bin/env python3
"""glyphsrc.py - run 7 probe: watchpoint an EWRAM/VRAM range and, on each hit,
dump the firing frame's stack slots, the printer art-source pointer chain, the
u16 index table and any --peek regions - so the code->slice / narrow-index
rules can be read straight off the trace.

Harness = tools/shared/tools/ramwp.py (mGBA debugger attach + `entered`
callback, route grammar, watchpoint arming); adds full 32-bit registers, sp,
a named stack-slot dump, and hex dumps of the source chain:

  rec = u32[sp+0x28]          the printer's glyph-record pointer
  P   = u32[rec+8]            the art-source base (ROM slice table or EWRAM)
  T   = u32[sp+0x24]+0xF88    the u16 index table the dst-base computation reads

  python3 -X utf8 tools/glyphsrc.py ROM --route ROUTE.txt --from 1100 --frames 1500 \
      --range 0x020329E0:0x80:4 --max 200 --peek 0x0202A9AE:12

--slots takes comma-separated hex offsets dumped as u32 at [sp+off] (defaults
to the printer frame's known slots). --peek takes ADDR:LEN regions (any
segment: ROM 0x08, EWRAM 0x02, IWRAM 0x03, VRAM 0x06, SRAM 0x0E).
"""
import argparse
import collections
import os
import sys

_SHARED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools")
sys.path.insert(0, _SHARED)  # mgba_env lives beside the shared ramwp

from mgba_env import check_arm_window, ensure_env, KEYS, plan_of  # noqa: E402
ensure_env()  # sys.path + the LD_PRELOAD re-exec; must precede the bindings
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB  # noqa: E402
from mgba import log as _log  # noqa: E402
import mgba.core  # noqa: E402
from mgba._pylib import ffi, lib  # noqa: E402

_log.silence()

NAMES = "r0 r1 r2 r3 r4 r5 r6 r7 r8 r9 sl fp ip sp lr pc".split()
TYPES = {"write": lib.WATCHPOINT_WRITE, "read": lib.WATCHPOINT_READ,
         "rw": lib.WATCHPOINT_RW, "change": lib.WATCHPOINT_WRITE_CHANGE}
DEFAULT_SLOTS = [0x24, 0x28, 0x2C, 0x30, 0x44, 0x48, 0x4C, 0x50,
                 0x54, 0x58, 0x5C, 0x60, 0x64, 0x68, 0x78]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--route", required=True)
    ap.add_argument("--frames", type=int, required=True)
    ap.add_argument("--from", dest="frm", type=int, default=0,
                    help="run this many frames before arming the watchpoint "
                         "(must be < --frames, the TOTAL run length, and inside the route plan)")
    ap.add_argument("--addr", type=lambda x: int(x, 0))
    ap.add_argument("--range", help="ARM:LEN[:STEP] - one watchpoint every STEP")
    ap.add_argument("--type", default="write", choices=sorted(TYPES))
    ap.add_argument("--max", type=int, default=50, help="detailed hits to print")
    ap.add_argument("--sav")
    ap.add_argument("--peek", action="append", default=[],
                    help="ADDR:LEN - hex dump this region at every hit")
    ap.add_argument("--slots", default=",".join("%x" % o for o in DEFAULT_SLOTS),
                    help="comma list of hex stack offsets dumped at [sp+off]")
    ap.add_argument("--src", action="store_true",
                    help="at each hit with a plausible EWRAM rec, dump the rec object, "
                         "P=u32[rec+8], and the composite-writer source window "
                         "(src = P + [sp+58]*([sp+64]+r6-[sp+54]) + rnd(r9/2) - 4)")
    ap.add_argument("--pc-show", metavar="HEX",
                    help="summary line with the hit count for exactly this pc "
                        "(hex); the top-12 table hides rare pcs under hot noise")
    ap.add_argument("--pc-only", metavar="HEX",
                    help="only emit detail blocks for hits at exactly this pc "
                        "(hex); every hit still counts in the totals, and the "
                        "--max budget applies to emitted blocks only")
    ap.add_argument("--r3dump", type=int, default=0, metavar="LEN",
                    help="at each hit, hexdump LEN bytes at r3 (the live read pointer "
                         "of the composite writer, EWRAM art row + pad window)")
    a = ap.parse_args()
    check_arm_window(a.frm, a.frames, plan_of(a.route))

    rom = open(a.rom, "rb").read()
    dis = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    core = mgba.core.load_path(a.rom)
    if core is None:
        raise SystemExit(f"mGBA could not load {a.rom}")
    core.reset()
    if a.sav:
        sram = core.memory.sram
        for i, b in enumerate(open(a.sav, "rb").read()):
            sram.u8[i] = b

    SEG = [("iwram", 0x03000000, core.memory.iwram), ("wram", 0x02000000, core.memory.wram),
           ("vram", 0x06000000, core.memory.vram), ("sram", 0x0E000000, core.memory.sram)]

    def seg_of(addr):
        for name, base, s in SEG:
            if base <= addr < base + 0x100000:
                return name, s, addr - base
        return None, None, None

    def rd_u32(addr):
        # NOTE: the binding's .u32/.u16 views are corrupt (wrong data, truncated
        # slices - verified 2026-12-14 in run 9); only .u8 reads correctly.
        name, s, off = seg_of(addr)
        if s is not None and off + 4 <= (0x8000 if name == "iwram" else 0x40000):
            return (s.u8[off] | s.u8[off + 1] << 8 | s.u8[off + 2] << 16 | s.u8[off + 3] << 24)
        if 0x08000000 <= addr < 0x08000000 + len(rom):
            o = addr - 0x08000000
            return rom[o] | rom[o + 1] << 8 | rom[o + 2] << 16 | rom[o + 3] << 24
        return None

    def hexdump(addr, n):
        out = []
        for base in range(0, n, 16):
            row = []
            for i in range(min(16, n - base)):
                name, s, off = seg_of(addr + base + i)
                # off is already this byte's segment offset (the old off + i
                # double-indexed: byte i read addr+2i - corrupts every dump).
                if s is not None and off < (0x8000 if name == "iwram" else 0x40000):
                    row.append(s.u8[off])
                elif 0x08000000 <= addr + base + i < 0x08000000 + len(rom):
                    row.append(rom[addr + base + i - 0x08000000])
                else:
                    row.append(0xFF)
            out.append("%08X %s" % (addr + base, " ".join("%02X" % b for b in row)))
        return "\n".join("      " + l for l in out)

    peeks = [tuple(int(x, 0) for x in s.split(":")) for s in a.peek]
    slots = [int(x, 16) for x in a.slots.split(",") if x.strip()]

    hits = [0]
    shown = [0]
    per_pc = collections.Counter()
    per_addr = collections.Counter()
    skipped = collections.Counter()  # reason -> count of non-watchpoint entries dropped
    illegal_pc = collections.Counter()  # pc -> count of ILLEGAL_OP entries (pass 211 repair)
    pc_only = int(a.pc_only, 16) if a.pc_only else None

    def entered(dbg, reason, info):
        if reason != lib.DEBUGGER_ENTER_WATCHPOINT:
            # mGBA invokes `entered` for every debugger entry, not just watchpoint
            # hits. Non-watchpoint reasons (illegal-op / manual / breakpoint / ...)
            # carry a different info union, so reading them as info.type.wp yields
            # garbage: on the edited build the nop range at 0x08042BAC fired ~317k
            # such entries that drowned the 60-store census, and the shipped run's
            # pc=0x0000001C noise is the same class. Only DEBUGGER_ENTER_WATCHPOINT
            # carries a valid info.type.wp; sample the pc only for those.
            skipped[reason] += 1
            if reason == lib.DEBUGGER_ENTER_ILLEGAL_OP:
                illegal_pc[core.cpu.pc & 0xFFFFFFFF] += 1
            return
        pc = core.cpu.pc
        lr = core.cpu.gprs[14]
        sp = core.cpu.gprs[13]
        per_pc[pc] += 1
        per_addr[info.address] += 1
        hits[0] += 1
        if pc_only is not None and pc != pc_only:
            return  # counted in the totals; no detail block, no --max spend
        shown[0] += 1
        if shown[0] > a.max:
            return
        print("HIT %-3d f=%-6d pc=%08X lr=%08X addr=%08X old=%08X new=%08X access=%d"
              % (shown[0], core.frame_counter, pc, lr, info.address,
                 info.type.wp.oldValue, info.type.wp.newValue,
                 info.type.wp.accessType), flush=True)
        # libmgba gprs come back as signed c_int; mask to u32 so high-bit-set
        # regs never print with a leading '-' (pass 194: that broke the sim's
        # reg regex and silently dropped 9 of 36 stager hits).
        print("      " + " ".join("%s=%08X" % (n, core.cpu.gprs[i] & 0xFFFFFFFF)
                                  for i, n in enumerate(NAMES)), flush=True)
        for off in slots:
            v = rd_u32(sp + off)
            print("      [sp+%02X] = %s" % (off, "%08X" % v if v is not None else "????????"),
                  flush=True)
        if a.r3dump:
            print("      r3=%08X:" % (core.cpu.gprs[3] & 0xFFFFFFFF), flush=True)
            print(hexdump(core.cpu.gprs[3] & 0xFFFFFFFF, a.r3dump), flush=True)
        rec = rd_u32(sp + 0x28)
        base = rd_u32(sp + 0x24)
        if rec is not None:
            p = rd_u32(rec + 8)
            print("      rec=%08X P=u32[rec+8]=%s" % (rec, "%08X" % p if p is not None else "????????"),
                  flush=True)
            if p is not None:
                print(hexdump(p, 64), flush=True)
        if base is not None:
            t = base + 0xF88
            u16s = []
            for i in range(16):
                name, s, off = seg_of(t + i * 2)
                if s is not None:
                    u16s.append(s.u8[off] | s.u8[off + 1] << 8)
                else:
                    u16s.append(0)
            print("      T=u32[sp+24]+0xF88=%08X u16: %s" % (t, " ".join("%04X" % v for v in u16s)),
                  flush=True)
        for pa, pn in peeks:
            print("      peek %08X:" % pa, flush=True)
            print(hexdump(pa, pn), flush=True)
        if a.src and rec is not None and 0x02000000 <= rec < 0x03008000:
            p = rd_u32(rec + 8)
            print("      SRC rec=%08X P=%s" % (rec, "%08X" % p if p else "????????"), flush=True)
            if p:
                print(hexdump(rec, 0x18), flush=True)
                print(hexdump(p, 0x40), flush=True)
                g = core.cpu.gprs
                s54, s58, s64 = (rd_u32(sp + 0x54), rd_u32(sp + 0x58), rd_u32(sp + 0x64))
                if None not in (s54, s58, s64):
                    def rnd(x):
                        return (x + (x >> 31)) >> 1 if x < 1 << 31 else x >> 1
                    # r6 at the store hit is post-increment; the source read
                    # (0x42B98) used r6-1.
                    src = p + s58 * (s64 + g[6] - 1 - s54) + rnd(g[9]) - 4
                    print("      src=%08X r6=%d r9=%d s54=%08X s58=%08X s64=%08X s60=%08X"
                          % (src, g[6], g[9], s54, s58, s64, rd_u32(sp + 0x60) or 0), flush=True)
                    print(hexdump(src, 0x10), flush=True)
        for ins in dis.disasm(rom[max(0, pc - 0x08000000 - 12):max(0, pc - 0x08000000) + 2],
                              max(0, pc - 0x08000000 - 12)):
            print("        %08X  %s %s" % (ins.address + 0x08000000, ins.mnemonic, ins.op_str),
                  flush=True)

    cb = ffi.callback("void (struct mDebugger*, enum mDebuggerEntryReason,"
                      " struct mDebuggerEntryInfo*)", entered)

    # Not mDebuggerCreate(DEBUGGER_CLI): build the bare debugger, mDebuggerAttach wires it.
    dbg = ffi.new("struct mDebugger *")
    dbg.core = core._core
    dbg.type = lib.DEBUGGER_CUSTOM
    lib.mDebuggerAttach(dbg, core._core)
    dbg.entered = cb
    keep = []
    if (a.addr is None) == (a.range is None):
        raise SystemExit("give exactly one of --addr / --range")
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
            frame += 1
        core.set_keys(raw=0)
    print("ran %d frames, %d hits (%s)" % (frame, hits[0], a.type))
    if skipped:
        rnames = {lib.DEBUGGER_ENTER_MANUAL: "MANUAL", lib.DEBUGGER_ENTER_ATTACHED: "ATTACHED",
                  lib.DEBUGGER_ENTER_BREAKPOINT: "BREAKPOINT",
                  lib.DEBUGGER_ENTER_ILLEGAL_OP: "ILLEGAL_OP",
                  lib.DEBUGGER_ENTER_STACK: "STACK"}
        for r, n in skipped.most_common():
            print("  skipped non-watchpoint reason %s x%d" % (rnames.get(r, "?%d" % r), n))
    if illegal_pc:
        for pc, n in illegal_pc.most_common(12):
            o = max(0, pc - 0x08000000 - 6)
            insns = list(dis.disasm(rom[o:o + 16], o))
            ctx = " | ".join("%08X %s %s" % (i.address, i.mnemonic, i.op_str)
                             for i in insns[:5])
            print("  illegal_op pc %08X x%-4d ctx: %s" % (pc, n, ctx))
    if pc_only is not None:
        print("  --pc-only %s: %d detail block(s) emitted" % (a.pc_only, shown[0]))
    for ad, n in sorted(per_addr.items()):
        print("  addr %08X x%d" % (ad, n))
    if a.pc_show:
        print("  pc %s x%d" % (a.pc_show, per_pc.get(int(a.pc_show, 16), 0)))
    for pc, n in per_pc.most_common(12):
        o = max(0, pc - 0x08000000 - 4)
        ins = next(dis.disasm(rom[o:o + 6], o), None)
        print("  %s pc %08X x%-4d prev: %s" % (
            a.type, pc, n, "%s %s" % (ins.mnemonic, ins.op_str) if ins else "?"))


if __name__ == "__main__":
    main()