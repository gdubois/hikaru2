#!/usr/bin/env python3
"""mgba_bp.py - mGBA breakpoint probe: what arguments does this routine get at runtime?

Watchpoints cannot see the engine's word-wise copiers (docs/skill-gotchas.md), so the
reliable way to map a data chain is to break on the copier CALL SITE and read the argument
registers. Break on N routines, run a route, print PC/LR/r0-r3 (plus the C strings found in
any of the four argument registers) for every hit.

  LD_PRELOAD=$PWD/tools/mgba-build/mmgba-shim.so python3 tools/mgba_bp.py ROM \
      --bp 0x08029044 --bp 0x0802906c [--nostr] [--route tools/routes/x.txt] --frames 7801 \
      [--poke 800:0x0202A9A8:6] [--max 40]

Addresses are GBA bus addresses (ROM 0x08000000+). mGBA steps one instruction, then
checks breakpoints, so a hit prints AFTER the --bp instruction has executed: the printed
pc is the following address and r0-r3 are their post-instruction values. At a routine's
first instruction the call arguments are still in r0-r3 unless that instruction
overwrites them.
"""
import argparse
import collections
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools"))
from mgba_env import parse_pokes, poke  # noqa: E402  (boot seam: sys.path + the LD_PRELOAD re-exec at import)
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB  # noqa: E402
from mgba import log as _log  # noqa: E402
import mgba.core  # noqa: E402
from mgba._pylib import ffi, lib  # noqa: E402

_log.silence()
from mgba_run import KEYS, plan_of  # noqa: E402

NAMES = "r0 r1 r2 r3".split()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--bp", action="append", type=lambda x: int(x, 0), required=True,
                    help="breakpoint address (repeatable)")
    ap.add_argument("--route", required=True)
    ap.add_argument("--frames", type=int, required=True)
    ap.add_argument("--poke", action="append", default=[])
    ap.add_argument("--max", type=int, default=40, help="detailed hits to print")
    ap.add_argument("--nostr", action="store_true", help="skip the r0-r3 C-string dump")
    a = ap.parse_args()

    rom = open(a.rom, "rb").read()
    dis = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    core = mgba.core.load_path(a.rom)
    if core is None:
        raise SystemExit(f"mGBA could not load {a.rom}")
    core.reset()

    def cstr(addr, n=24):
        """NUL-terminated string at a bus address, or None if it is not readable text."""
        if addr is None:
            return None
        if 0x08000000 <= addr < 0x08100000:
            raw = rom[addr - 0x08000000:]
        elif 0x02000000 <= addr < 0x02040000:
            seg, off = core.memory.wram, addr - 0x02000000
            raw = bytes(seg.u8[off:off + n])
        elif 0x03000000 <= addr < 0x03008000:
            seg, off = core.memory.iwram, addr - 0x03000000
            raw = bytes(seg.u8[off:off + n])
        else:
            return None
        raw = raw.split(b"\0")[0]
        return raw.decode("shift_jis", "replace") if raw else None

    hits = [0]
    per_bp = collections.Counter()

    def entered(dbg, reason, info):
        pc = core.cpu.pc & 0xFFFFFF
        lr = core.cpu.gprs[14] & 0xFFFFFF
        per_bp[pc] += 1
        hits[0] += 1
        if hits[0] <= a.max:
            regs = [core.cpu.gprs[i] & 0xFFFFFF for i in range(4)]
            print("HIT %-3d f=%-6d pc=%06X lr=%06X  %s"
                  % (hits[0], core.frame_counter, pc, lr,
                     " ".join("%s=%06X" % (n, v) for n, v in zip(NAMES, regs))), flush=True)
            if not a.nostr:
                for n, v in zip(NAMES, regs):
                    s = cstr(v)
                    if s:
                        print("      %s -> %r" % (n, s), flush=True)
            for ins in dis.disasm(rom[max(0, pc - 12):pc + 2], max(0, pc - 12)):
                print("        %06X  %s %s" % (ins.address, ins.mnemonic, ins.op_str), flush=True)

    cb = ffi.callback("void (struct mDebugger*, enum mDebuggerEntryReason,"
                      " struct mDebuggerEntryInfo*)", entered)
    dbg = ffi.new("struct mDebugger *")
    dbg.core = core._core
    dbg.type = lib.DEBUGGER_CUSTOM
    lib.mDebuggerAttach(dbg, core._core)
    dbg.entered = cb

    pokes = parse_pokes(a.poke)

    keep = []
    for ad in a.bp:
        b = ffi.new("struct mBreakpoint *")
        b.address = ad
        b.segment = -1
        # mGBA's ARM platform aborts on BREAKPOINT_SOFTWARE (unimplemented TODO,
        # src/arm/debugger/debugger.c ARMDebuggerSetBreakpoint); hardware breakpoints
        # are the supported kind - checked every instruction by ARMDebuggerCheckBreakpoints.
        b.type = lib.BREAKPOINT_HARDWARE
        b.condition = ffi.NULL
        dbg.platform.setBreakpoint(dbg.platform, b)
        keep.append(b)
    print("armed %d breakpoint(s): %s" % (len(a.bp), " ".join("%06X" % x for x in a.bp)),
          flush=True)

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
            # core.run_frame() -> _GBACoreRunFrame -> ARMRunLoop steps in a tight
            # `while (cycles < nextEvent)` loop and NEVER calls checkBreakpoints, so PC
            # breakpoints armed on the debugger platform are never consulted (0 hits,
            # fast runtime). mDebuggerRunFrame is the debugger-driven run: it loops
            # mDebuggerRun (state RUNNING + breakpoints -> core->step one instruction +
            # platform->checkBreakpoints) until the frame counter advances, so every
            # instruction is checked. A hit sets state=PAUSED via mDebuggerEnter; with no
            # `paused` callback the next mDebuggerRun flips it back to RUNNING, so the
            # route auto-resumes after each hit. One call == one frame, keeping `frame`
            # and the poke schedule in lockstep with run_frame.
            lib.mDebuggerRunFrame(dbg)
            for f0, ad, val, w in pokes:
                if f0 == frame:
                    poke(core, ad, val, w)
            frame += 1
        core.set_keys(raw=0)
    print("ran %d frames, %d hits" % (frame, hits[0]))
    for pc, n in per_bp.most_common(12):
        ins = next(dis.disasm(rom[max(0, pc - 4):pc + 2], max(0, pc - 4)), None)
        print("  bp pc %06X x%-4d at: %s" % (
            pc, n, "%s %s" % (ins.mnemonic, ins.op_str) if ins else "?"))


if __name__ == "__main__":
    main()
