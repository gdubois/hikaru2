#!/usr/bin/env python3
"""Single-step from FRAME-1; log every DMA2 register write (0xD0/0xD4/0xD8)
until the VRAM window changes. Prints the transfer that lands in the window."""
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
    ap.add_argument("--at", type=int, required=True)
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
    io = core.memory.io.u32
    before = bytes(bytearray(view[addr:addr + ln]))
    regs = {0xD0: io[0xD0//4], 0xD4: io[0xD4//4], 0xD8: io[0xD8//4]}
    pending = None
    for step in range(a.max_steps):
        core.step()
        pc = core.cpu.pc & 0x0FFFFFFF
        for off in (0xD0, 0xD4, 0xD8):
            v = io[off//4]
            if v != regs[off]:
                regs[off] = v
                if off == 0xD8 and (v & 0x80000000):
                    print(f"step {step+1} pc {pc:08X} DMA2 enable: dst {regs[0xD0]:08X} src {regs[0xD4]:08X} cnt {v:08X}")
                else:
                    print(f"step {step+1} pc {pc:08X} IO {off:#x} = {v:08X}")
        now = bytes(bytearray(view[addr:addr + ln]))
        if now != before:
            print(f"WINDOW CHANGED at step {step+1} pc {pc:08X}")
            break
    else:
        print("no change")
if __name__ == "__main__": main()
