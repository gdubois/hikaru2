#!/usr/bin/env python3
"""Break at the 0x8088 tile uploader; dump descriptor fields + source.

Descriptor at r0: A=[r0] (glyph-set idx), B=[r0+1] (count),
C=u16[r0+2], D=s16[r0+6], E=s16[r0+10]; dest tile = C+D (OBJ VRAM
0x06010000 + tile*32). Prints only hits with --tile (default 192) or all
with --all. Usage: bp_desc.py ROM --tile 192 --route R --frames N [--poke ...]
"""
import argparse
import sys

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools"))
from mgba_env import parse_pokes, poke  # noqa: E402  (boot seam: sys.path + LD_PRELOAD re-exec)
import mgba.core  # noqa: E402
from mgba._pylib import ffi, lib  # noqa: E402
from mgba import log as _log  # noqa: E402
from mgba_run import KEYS, plan_of  # noqa: E402

_log.silence()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--route", required=True)
    ap.add_argument("--frames", type=int, required=True)
    ap.add_argument("--poke", action="append", default=[])
    ap.add_argument("--tile", type=lambda x: int(x, 0), default=192)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--max", type=int, default=20)
    a = ap.parse_args()

    core = mgba.core.load_path(a.rom)
    if core is None:
        raise SystemExit("mGBA could not load %s" % a.rom)
    core.reset()

    n = [0]

    def entered(dbg, reason, info):
        pc = core.cpu.pc & 0xFFFFFF
        r0 = core.cpu.gprs[0] & 0xFFFFFFFF
        if not 0x02000000 <= r0 < 0x02040000:
            return
        off = r0 - 0x02000000
        w = core.memory.wram.u8
        A, B = int(w[off]), int(w[off + 1])
        C = w[off + 2] | (w[off + 3] << 8)
        D = w[off + 6] | (w[off + 7] << 8)
        D -= 0x10000 if D & 0x8000 else 0
        E = w[off + 10] | (w[off + 11] << 8)
        E -= 0x10000 if E & 0x8000 else 0
        if not a.all and C + D != a.tile:
            return
        n[0] += 1
        if n[0] <= a.max:
            print("HIT %-3d f=%-6d desc=%08X A=%02X B=%02X C=%d D=%d E=%d tile=%d "
                  "r1=%06X r2=%06X r3=%08X lr=%06X"
                  % (n[0], core.frame_counter, r0, A, B, C, D, E, C + D,
                     core.cpu.gprs[1] & 0xFFFFFF, core.cpu.gprs[2] & 0xFFFFFF,
                     core.cpu.gprs[3] & 0xFFFFFFFF, core.cpu.gprs[14] & 0xFFFFFF),
                  flush=True)

    cb = ffi.callback("void (struct mDebugger*, enum mDebuggerEntryReason,"
                      " struct mDebuggerEntryInfo*)", entered)
    dbg = ffi.new("struct mDebugger *")
    dbg.core = core._core
    dbg.type = lib.DEBUGGER_CUSTOM
    lib.mDebuggerAttach(dbg, core._core)
    dbg.entered = cb
    b = ffi.new("struct mBreakpoint *")
    b.address = 0x08008088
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
            for f0, ad, val, _w in pokes:
                if f0 == frame:
                    poke(core, ad, val, _w)
            frame += 1
        core.set_keys(raw=0)
    print("ran %d frames, %d matching hits" % (frame, n[0]))


if __name__ == "__main__":
    main()
