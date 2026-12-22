#!/usr/bin/env python3
"""Full-register watchpoint for the tile printer hook (pass 230).

Breaks at 0x08042BE0 (hit after `mov r3, r8`, so r4/r8/r10/sp are intact)
and dumps all gprs plus the printer's stack slots and the glyph struct
fields. Used to find the discriminator between the footer font (needs the
-4 selector shift) and the pill fonts (original offset correct).
"""
import argparse
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools"))
from mgba_env import parse_pokes, poke  # noqa: E402
from mgba import log as _log  # noqa: E402
import mgba.core  # noqa: E402
from mgba._pylib import ffi, lib  # noqa: E402

_log.silence()
from mgba_run import KEYS, plan_of  # noqa: E402


def read_mem(core, addr, n):
    if 0x02000000 <= addr < 0x02040000:
        off = addr - 0x02000000
        return bytes(core.memory.wram.u8[off:off + n])
    if 0x03000000 <= addr < 0x03008000:
        off = addr - 0x03000000
        return bytes(core.memory.iwram.u8[off:off + n])
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--bp", type=lambda x: int(x, 0), default=0x08042BE0)
    ap.add_argument("--route", required=True)
    ap.add_argument("--frames", type=int, required=True)
    ap.add_argument("--poke", action="append", default=[])
    ap.add_argument("--max", type=int, default=20)
    ap.add_argument("--from-frame", type=int, default=0)
    a = ap.parse_args()

    core = mgba.core.load_path(a.rom)
    if core is None:
        raise SystemExit(f"mGBA could not load {a.rom}")
    core.reset()

    hits = [0]

    def entered(dbg, reason, info):
        if core.frame_counter < a.from_frame or hits[0] >= a.max:
            return
        hits[0] += 1
        g = [core.cpu.gprs[i] & 0xFFFFFFFF for i in range(16)]
        sp = g[13]
        print("HIT %d f=%d pc=%06X r4=%d r8=%d r10=%d r9=%d sp=%06X r12=%08X r0=%08X"
              % (hits[0], core.frame_counter, g[15] & 0xFFFFFF, g[4], g[8], g[10], g[9], sp, g[12], g[0]), flush=True)
        print("    gprs: " + " ".join("r%d=%08X" % (i, g[i]) for i in range(15)), flush=True)
        braw = read_mem(core, g[12] & 0xFFFFFFFF, 0x40)
        if braw:
            print("    bitmap@%08X: %s" % (g[12], braw.hex()), flush=True)
        wraw = read_mem(core, g[3] & 0xFFFFFFFF, 8)
        if wraw:
            print("    window@%08X: %s r3=%08X" % (g[3], wraw.hex(), g[3]), flush=True)
        raw = read_mem(core, sp, 0x80)
        if raw:
            for off in (0x28, 0x3C, 0x40, 0x44, 0x48, 0x4C, 0x50, 0x54, 0x58, 0x60, 0x64, 0x68, 0x6C, 0x70, 0x74):
                print("    [sp+%02X] = %08X" % (off, struct.unpack_from("<I", raw, off)[0]), flush=True)
            sp28 = struct.unpack_from("<I", raw, 0x28)[0]
            sraw = read_mem(core, sp28, 0x40)
            if sraw:
                print("    struct %06X: %s" % (sp28, " ".join(
                    "h%02X=%04X" % (o, struct.unpack_from("<H", sraw, o)[0]) for o in range(0, 0x30, 2))), flush=True)

    cb = ffi.callback("void (struct mDebugger*, enum mDebuggerEntryReason,"
                      " struct mDebuggerEntryInfo*)", entered)
    dbg = ffi.new("struct mDebugger *")
    dbg.core = core._core
    dbg.type = lib.DEBUGGER_CUSTOM
    lib.mDebuggerAttach(dbg, core._core)
    dbg.entered = cb

    b = ffi.new("struct mBreakpoint *")
    b.address = a.bp
    b.segment = -1
    b.type = lib.BREAKPOINT_HARDWARE
    b.condition = ffi.NULL
    dbg.platform.setBreakpoint(dbg.platform, b)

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
