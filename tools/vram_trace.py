#!/usr/bin/env python3
"""Who writes this VRAM byte? Single-step trace of the glyph composer.

    python3 tools/vram_trace.py ROM --route ROUTE --watch vram:0x106A0 \
        --ref vramdump.bin [--max-steps N] [--context N] [--mark ADDRS]

Runs the route until the watched BYTE (byte address inside the region) first
equals the value found at the same offset in REF, then re-runs to the previous
frame and single-steps, printing the instruction that stored it, the distinct
PCs just before it, the registers, and the DMA registers. tools/hg03_trace.py
indexes its watch by u16 unit; here the address is a byte address.
"""
import argparse
import glob
import os
import sys
from capstone import CS_ARCH_ARM, CS_MODE_THUMB, Cs

TOOLS = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(TOOLS, "mgba-build")
for _p in glob.glob(os.path.join(BUILD, "python", "lib.*")):
    sys.path.insert(0, _p)

sys.path.insert(0, os.path.join(TOOLS, "shared", "tools"))
import mgba_env  # noqa: F401,E402  (re-execs with mgba-shim.so preloaded; must precede the bindings)
from mgba import log as _log  # noqa: E402
import mgba.core  # noqa: E402

_log.silence()
sys.path.insert(0, TOOLS)
from hg03_trace import dump_dma  # noqa: E402
from mgba_run import KEYS, plan_of  # noqa: E402


def run_to(route, rom_path, to_frame=None, watch=None, want=None, region="vram"):
    """Cold-boot ROM, follow ROUTE, stop at a frame or when a byte takes a value."""
    core = mgba.core.load_path(rom_path)
    core.reset()
    n = 0
    view = getattr(core.memory, region).u8

    def hit():
        return watch is not None and view[watch] == want

    for span, keys in plan_of(route):
        if to_frame is not None and n >= to_frame:
            return core, n
        mask = 0
        for k in keys.split("|"):
            if k in KEYS:
                mask |= 1 << getattr(core, KEYS[k])
        for _ in range(span):
            if to_frame is not None and n >= to_frame:
                return core, n
            core.set_keys(raw=mask)
            core.run_frame()
            n += 1
            if hit():
                return core, n
        core.set_keys(raw=0)
    while to_frame is None and not hit() and n < 40000:
        core.run_frame()
        n += 1
    return core, (n if hit() else None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--route", required=True)
    ap.add_argument("--watch", required=True, help="region:BYTEADDR e.g. vram:0x106A0")
    ap.add_argument("--ref", required=True, help="dump file to read wanted byte from")
    ap.add_argument("--max-steps", type=int, default=400000)
    ap.add_argument("--context", type=int, default=60, help="PCs to print")
    ap.add_argument("--mark", default="", help="comma list of extra byte addrs to log")
    a = ap.parse_args()

    region, at = a.watch.split(":")
    at = int(at, 0)
    want = open(a.ref, "rb").read()[at]
    rom = open(a.rom, "rb").read()

    core, hit = run_to(a.route, a.rom, watch=at, want=want, region=region)
    print("%s byte 0x%X == %02X first at frame %s" % (region, at, want, hit), flush=True)
    if hit is None:
        return
    core, _ = run_to(a.route, a.rom, to_frame=hit - 1, region=region)
    view = getattr(core.memory, region).u8
    marks = [int(x, 0) for x in a.mark.split(",")] if a.mark else []
    mvals = [view[m] for m in marks]
    before = view[at]
    pcs = []
    dis = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    for step in range(a.max_steps):
        core.step()
        pc = core.cpu.pc & 0xFFFFFF
        now = view[at]
        mnow = [view[m] for m in marks]
        if mnow != mvals:
            for m, old in zip(marks, mvals):
                if old != mnow[marks.index(m)]:
                    print("  marker 0x%X: %02X -> %02X at step %d pc %06X"
                          % (m, old, mnow[marks.index(m)], step, pc), flush=True)
            mvals = mnow
        if now == want and before != want:
            code = rom[pc:pc + 4] if pc < len(rom) else b""
            ins = next(dis.disasm(code, pc), None)
            print("STORE at step %d: %06X %s" % (
                step, pc, "%s %s" % (ins.mnemonic, ins.op_str) if ins else "?"))
            seen, uniq = set(), []
            for p in reversed(pcs[-a.context:]):
                if p not in seen:
                    seen.add(p)
                    uniq.append("%06X" % p)
            print("recent PCs (newest first):", " ".join(uniq))
            g = core.cpu.gprs
            print("r0-r12:", " ".join("%08X" % (core.cpu.gprs[i] & 0xFFFFFFFF)
                                      for i in range(13)))
            print("sp=%08X lr=%08X" % (g[13] & 0xFFFFFF, g[14] & 0xFFFFFF))
            dump_dma(core)
            return
        before = now
        pcs.append(pc)
    print("not written in %d steps of frame %d" % (a.max_steps, hit))


if __name__ == "__main__":
    main()
