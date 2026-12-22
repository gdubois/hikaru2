#!/usr/bin/env python3
"""bp_full.py - like mgba_bp.py but prints full 32-bit registers.

  python3 tools/bp_full.py ROM --bp 0x0804294E --route ROUTE --frames N \
      [--poke 800:0x0202A9A8:6] [--max 8]
"""
import argparse, collections, os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools"))
from mgba_env import parse_pokes, poke  # noqa: E402
from mgba import log as _log  # noqa: E402
import mgba.core  # noqa: E402
from mgba._pylib import ffi, lib  # noqa: E402
_log.silence()
from mgba_run import KEYS, plan_of  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--bp", action="append", type=lambda x: int(x, 0), required=True)
    ap.add_argument("--route", required=True)
    ap.add_argument("--frames", type=int, required=True)
    ap.add_argument("--poke", action="append", default=[])
    ap.add_argument("--max", type=int, default=8)
    ap.add_argument("--dump", help="write iwram+wram dumps on first hit: PREFIX")
    ap.add_argument("--win", action="store_true", help="at 0x42B98 break: print r3 window bytes + regs")
    ap.add_argument("--dump-each", action="store_true", help="dump descriptor halfwords at r1 on every hit")
    a = ap.parse_args()
    rom = open(a.rom, "rb").read()
    core = mgba.core.load_path(a.rom)
    core.reset()
    hits = [0]

    def entered(dbg, reason, info):
        hits[0] += 1
        if hits[0] <= a.max:
            regs = [core.cpu.gprs[i] for i in range(16)]
            print("HIT %d f=%d pc=%08X %s" % (
                hits[0], core.frame_counter, core.cpu.pc,
                " ".join("r%d=%08X" % (i, v) for i, v in enumerate(regs))), flush=True)
            if a.dump_each:
                r1 = regs[1]
                seg = core.memory.iwram if 0x03000000 <= r1 < 0x03008000 else core.memory.wram
                off = (r1 - 0x03000000) if 0x03000000 <= r1 < 0x03008000 else (r1 - 0x02000000)
                hw = " ".join("%d" % struct.unpack_from("<h", bytes(bytearray(seg.u8[off:off + 24])), i * 2)[0] for i in range(12))
                print("   DESC r1=%08X hw: %s" % (r1, hw), flush=True)
            if a.win:
                r3 = regs[3]
                def mem(addr, n):
                    if 0x08000000 <= addr < 0x0A000000:
                        return rom[(addr - 0x08000000) % len(rom): (addr - 0x08000000) % len(rom) + n]
                    if 0x02000000 <= addr < 0x02040000:
                        return bytes(bytearray(core.memory.wram.u8[addr - 0x02000000: addr - 0x02000000 + n]))
                    if 0x03000000 <= addr < 0x03008000:
                        return bytes(bytearray(core.memory.iwram.u8[addr - 0x03000000: addr - 0x03000000 + n]))
                    return b"?" * n
                print("   WIN r3=%08X bytes=%s r6=%d r9=%d r10=%d" % (
                    r3, mem(r3, 8).hex(" "), regs[6], regs[9], regs[10]), flush=True)
            if a.dump and hits[0] == 1:
                iw = core.memory.iwram
                open(a.dump + "_iwram.bin", "wb").write(bytes(bytearray(iw.u8[0:iw.size])))
                wr = core.memory.wram
                open(a.dump + "_wram.bin", "wb").write(bytes(bytearray(wr.u8[0:wr.size])))
                print("dumped", a.dump)

    cb = ffi.callback("void (struct mDebugger*, enum mDebuggerEntryReason,"
                      " struct mDebuggerEntryInfo*)", entered)
    dbg = ffi.new("struct mDebugger *")
    dbg.core = core._core
    dbg.type = lib.DEBUGGER_CUSTOM
    lib.mDebuggerAttach(dbg, core._core)
    dbg.entered = cb
    keep = []
    for ad in a.bp:
        b = ffi.new("struct mBreakpoint *")
        b.address = ad
        b.segment = -1
        b.type = lib.BREAKPOINT_HARDWARE
        b.condition = ffi.NULL
        dbg.platform.setBreakpoint(dbg.platform, b)
        keep.append(b)
    print("armed %d breakpoint(s)" % len(a.bp), flush=True)
    pokes = parse_pokes(a.poke)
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
            core.set_keys(raw=mask)
            lib.mDebuggerRunFrame(dbg)
            for f0, ad, val, w in pokes:
                if f0 == frame:
                    poke(core, ad, val, w)
            frame += 1
        core.set_keys(raw=0)
    print("ran %d frames, %d hits" % (frame, hits[0]))


if __name__ == "__main__":
    main()
