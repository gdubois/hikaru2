#!/usr/bin/env python3
"""Run to FRAME-1; single-step; at each DMA-enable store (pc 0x732A) scan VRAM
for PATTERN; stop when the target window changes, reporting pattern offsets
seen at enable time (the source location)."""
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
    ap.add_argument("--ref", required=True)
    ap.add_argument("--at-off", type=lambda x: int(x, 0), required=True)
    ap.add_argument("--len", type=int, required=True)
    ap.add_argument("--win", required=True)
    ap.add_argument("--poke", action="append", default=[])
    ap.add_argument("--max-steps", type=int, default=3000000)
    a = ap.parse_args()
    pat = open(a.ref, "rb").read()[a.at_off:a.at_off + a.len]
    waddr, wln = [int(x, 0) for x in a.win.split(":")]
    pokes = {}
    for fr, addr, val, _w in parse_pokes(a.poke):
        pokes.setdefault(fr, []).append((addr, val))
    core, _ = run_to(a.route, a.rom, a.at - 1, pokes)
    view = core.memory.vram.u8
    before = bytes(bytearray(view[waddr:waddr + wln]))
    for step in range(a.max_steps):
        core.step()
        pc = core.cpu.pc & 0x0FFFFFFF
        if pc == 0x0800732A:
            buf = bytes(bytearray(view[0:0x18000]))
            hits = []
            i = buf.find(pat)
            while i >= 0:
                hits.append(hex(i)); i = buf.find(pat, i + 1)
            g = " ".join("%08X" % (core.cpu.gprs[j] & 0xFFFFFFFF) for j in range(16))
            print(f"step {step+1} DMA enable pc {pc:08X} regs {g}")
            print(f"   pattern offsets in VRAM now: {hits}")
        now = bytes(bytearray(view[waddr:waddr + wln]))
        if now != before:
            print(f"WINDOW CHANGED at step {step+1} pc {pc:08X}")
            return
    print("no change")
if __name__ == "__main__": main()
