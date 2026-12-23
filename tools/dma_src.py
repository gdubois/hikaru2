#!/usr/bin/env python3
"""Capture DMA source addresses for the flush that first writes a VRAM window.

Run ROUTE to FRAME-1 (with --poke), then single-step: record r0 at every
PC 0x7320 (str r0,[r2,#4] = DMA2SRC store), and stop when the window changes.
Prints the last DMA source before the change and all sources seen.
"""
import argparse, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools"))
import mgba_env  # noqa: F401,E402
from mgba import log as _log  # noqa: E402
import mgba.core  # noqa: E402
_log.silence()
from mgba_run import KEYS, plan_of  # noqa: E402
from mgba_env import parse_pokes, poke as poke32  # noqa: E402

def run_to(route, rom_path, stop_frame, pokes):
    core = mgba.core.load_path(rom_path); core.reset(); n = 0
    for span, keys in plan_of(route):
        mask = 0
        for k in keys.split("|"):
            if k in KEYS: mask |= 1 << getattr(core, KEYS[k])
        for _ in range(span):
            if n >= stop_frame: return core, n
            core.set_keys(raw=mask); core.run_frame(); n += 1
            if pokes and n in pokes:
                for pa, pv in pokes[n]: poke32(core, pa, pv)
        core.set_keys(raw=0)
    return core, n

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom"); ap.add_argument("--route", required=True)
    ap.add_argument("--at", type=int, required=True, help="frame whose window change to capture")
    ap.add_argument("--win", required=True)
    ap.add_argument("--poke", action="append", default=[])
    ap.add_argument("--max-steps", type=int, default=3000000)
    a = ap.parse_args()
    pokes = {}
    for fr, addr, val, _w in parse_pokes(a.poke):
        pokes.setdefault(fr, []).append((addr, val))
    addr, ln = [int(x, 0) for x in a.win.split(":")]
    core, _ = run_to(a.route, a.rom, a.at - 1, pokes)
    view = core.memory.vram.u8
    before = bytes(bytearray(view[addr:addr + ln]))
    srcs = []
    for step in range(a.max_steps):
        core.step()
        pc = core.cpu.pc & 0x0FFFFFFF
        if pc == 0x08007320:
            srcs.append(core.cpu.gprs[0] & 0xFFFFFFFF)
        now = bytes(bytearray(view[addr:addr + ln]))
        if now != before:
            print(f"window changed after {step+1} steps; {len(srcs)} DMA2SRC stores seen")
            for s in srcs[-8:]: print(f"  src {s:08X}")
            break
    else:
        print("no change in max_steps")
if __name__ == "__main__": main()
