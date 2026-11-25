#!/usr/bin/env python3
"""rambp.py - single-step until a RAM word changes, then dump who did it.

mGBA's Python core has no watchpoint API, so this is a stepped write-breakpoint:
run the route to --step-from, then `core.step()` while re-reading --len bytes at
--addr; on the first change print PC/LR, the recent PC trace (so the caller is
visible) and a hexdump of every register that points into EWRAM/IWRAM.

  LD_PRELOAD=$PWD/tools/mgba-build/mgba-shim.so python3 tools/rambp.py ROM \
      --route tools/routes/win9_record.txt --step-from 31430 --addr 0x02008788 --len 4

Steps are ~1.5k/frame, so keep --step-from close to the change frame (find it with
tools/ramwatch.py first).
"""
import argparse
import glob
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
for _p in glob.glob(os.path.join(TOOLS, "mgba-build", "python", "lib.*")):
    sys.path.insert(0, _p)

sys.path.insert(0, os.path.join(TOOLS, "shared", "tools"))
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB  # noqa: E402
import mgba_env  # noqa: F401,E402  (re-execs with mgba-shim.so preloaded; must precede the bindings)
from mgba import log as _log  # noqa: E402
import mgba.core  # noqa: E402

_log.silence()
sys.path.insert(0, TOOLS)
from mgba_run import KEYS, plan_of  # noqa: E402
from pcbreak import hexdump, run_to  # noqa: E402

NAMES = "r0 r1 r2 r3 r4 r5 r6 r7 r8 r9 sl fp ip sp lr pc".split()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--route", required=True)
    ap.add_argument("--addr", type=lambda x: int(x, 0), required=True)
    ap.add_argument("--len", dest="ln", type=lambda x: int(x, 0), default=4)
    ap.add_argument("--step-from", type=int, default=0)
    ap.add_argument("--max-steps", type=int, default=200000)
    ap.add_argument("--count", type=int, default=1, help="stop after N changes")
    ap.add_argument("--ctx", type=int, default=25, help="recent PCs to print")
    ap.add_argument("--sav")
    a = ap.parse_args()

    core, frame = run_to(a.route, a.rom, to_frame=a.step_from, sram=a.sav)
    print("ran %s frames, stepping from %s" % (frame, core.frame_counter), flush=True)
    if 0x02000000 <= a.addr < 0x02040000:
        view, off = core.memory.wram, a.addr - 0x02000000
    elif 0x03000000 <= a.addr < 0x03008000:
        view, off = core.memory.iwram, a.addr - 0x03000000
    else:
        raise SystemExit("--addr must be EWRAM or IWRAM")

    def now():
        return bytes(view[off + i] for i in range(a.ln))

    dis = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    prev, trace, hits = now(), [], 0
    for step in range(a.max_steps):
        core.step()
        cur = now()
        pc = core.cpu.pc & 0xFFFFFF
        if cur == prev:
            trace.append(pc)
            continue
        hits += 1
        ins = next(dis.disasm(rom[pc:pc + 4], pc), None)
        print("CHANGE %d at frame %s step %d: %s -> %s" %
              (hits, core.frame_counter, step, prev.hex(), cur.hex()), flush=True)
        print("  pc %06X: %s" % (pc, "%s %s" % (ins.mnemonic, ins.op_str) if ins else "?"))
        seen, uniq = set(), []
        for p in reversed(trace[-a.ctx * 6:]):
            if p not in seen:
                seen.add(p)
                uniq.append("%06X" % p)
        print("  recent PCs (newest first):", " ".join(uniq[:a.ctx]))
        print("  " + " ".join("%s=%08X" % (n, core.cpu.gprs[i] & 0xFFFFFFFF)
                              for i, n in enumerate(NAMES)))
        for i in range(15):
            v = core.cpu.gprs[i] & 0xFFFFFF
            if 0x02000000 <= v < 0x03008000:
                reg = "iwram" if v >= 0x03000000 else "wram"
                b0 = 0x03000000 if reg == "iwram" else 0x02000000
                print("%s (%s):" % (NAMES[i], reg))
                print(hexdump(getattr(core.memory, reg).u8, v - b0, 32))
        prev = cur
        if hits >= a.count:
            return
    print("no change in %d steps" % a.max_steps)


if __name__ == "__main__":
    main()
