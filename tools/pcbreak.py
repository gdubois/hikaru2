#!/usr/bin/env python3
"""pcbreak.py - run a route, then single-step until the CPU reaches a PC, and dump state.

  LD_PRELOAD=$PWD/tools/mgba-build/mgba-shim.so python3 tools/pcbreak.py ROM \
      --route tools/routes/win9_record.txt --step-from 27000 --pc 0x19da4 [--ctx 40]

mgba's Python API has no PC breakpoint, so this runs the route normally up to
--step-from (frames), then single-steps, watching `core.cpu.pc`. Steps are ~1.5k
per frame, so keep the pre-step window as short as the call site allows.
On a hit: registers, up to --ctx unique caller PCs (newest first), and a hexdump
of --dump bytes at every register that holds a GBA RAM pointer.
--count N stops after the Nth hit (default 1). --max-steps bounds the search.
"""
import argparse
import glob
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(TOOLS, "mgba-build")
for _p in glob.glob(os.path.join(BUILD, "python", "lib.*")):
    sys.path.insert(0, _p)

sys.path.insert(0, os.path.join(TOOLS, "shared", "tools"))
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB  # noqa: E402
import mgba_env  # noqa: F401,E402  (re-execs with mgba-shim.so preloaded; must precede the bindings)
from mgba import log as _log  # noqa: E402
import mgba.core  # noqa: E402

_log.silence()
sys.path.insert(0, TOOLS)
from mgba_run import KEYS, plan_of  # noqa: E402


def run_to(route, rom_path, to_frame=None, sram=None):
    """Cold-boot ROM (optionally into SRAM), follow ROUTE, stop at a frame."""
    core = mgba.core.load_path(rom_path)
    core.reset()
    if sram and os.path.exists(sram):
        mem = core.memory.sram
        for i, b in enumerate(open(sram, "rb").read()):
            mem.u8[i] = b
    n = 0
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
        core.set_keys(raw=0)
    return core, n


def hexdump(view, at, n):
    out = []
    for i in range(0, n, 16):
        row = " ".join("%02X" % view[(at + i + j) & 0xFFFF] for j in range(min(16, n - i)))
        out.append("  %08X  %s" % (at + i, row))
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--route", required=True)
    ap.add_argument("--pc", required=True, help="stop when cpu.pc == this (hex ok)")
    ap.add_argument("--step-from", type=int, default=0,
                    help="run this many frames normally before stepping")
    ap.add_argument("--max-steps", type=int, default=400000)
    ap.add_argument("--count", type=int, default=1, help="stop after N hits")
    ap.add_argument("--ctx", type=int, default=40, help="caller PCs to print")
    ap.add_argument("--dump", type=int, default=0x40, help="bytes to dump per RAM pointer")
    ap.add_argument("--sav", help="SRAM file to load before the run")
    a = ap.parse_args()

    want = int(a.pc, 0)
    rom = open(a.rom, "rb").read()
    core, frame = run_to(a.route, a.rom, to_frame=a.step_from, sram=a.sav)
    print("ran %s frames, stepping from %s" % (frame, core.frame_counter), flush=True)
    dis = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    pcs = []
    hits = 0
    for step in range(a.max_steps):
        core.step()
        pc = core.cpu.pc & 0xFFFFFF
        if pc != want:
            pcs.append(pc)
            continue
        hits += 1
        ins = next(dis.disasm(rom[pc:pc + 4], pc), None)
        print("HIT %d at frame %s step %d: %06X %s" % (
            hits, core.frame_counter, step, pc,
            "%s %s" % (ins.mnemonic, ins.op_str) if ins else "?"), flush=True)
        seen, uniq = set(), []
        for p in reversed(pcs[-a.ctx * 6:]):
            if p not in seen:
                seen.add(p)
                uniq.append("%06X" % p)
        print("recent PCs (newest first):", " ".join(uniq[:a.ctx]))
        names = "r0 r1 r2 r3 r4 r5 r6 r7 r8 r9 sl fp ip sp lr pc".split()
        print(" ".join("%s=%08X" % (n, core.cpu.gprs[i] & 0xFFFFFFFF)
                       for i, n in enumerate(names)))
        for i in range(15):
            v = core.cpu.gprs[i] & 0xFFFFFF
            if 0x02000000 <= v < 0x03008000:
                reg = "iwram" if v >= 0x03000000 else "wram"
                off = v - (0x03000000 if reg == "iwram" else 0x02000000)
                print("%s (%s):" % (names[i], reg))
                print(hexdump(getattr(core.memory, reg).u8, off, a.dump))
        if hits >= a.count:
            return
    print("no hit in %d steps" % a.max_steps)


if __name__ == "__main__":
    main()
