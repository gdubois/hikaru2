#!/usr/bin/env python3
"""dmawatch.py - log every DMA the game programs across a frame window.

  python3 -X utf8 tools/dmawatch.py ROM --route R --from 2900 --to 3000 \
      [--dest 0x60000000:0x60018000] [--ctx 20] [--regs-each]

Cold-boots ROM, runs the key route to --from frames, then CPU-single-steps until
--to frames, printing every frame boundary at which a DMA channel's SAD/DAD/LEN
changed AND its destination falls inside --dest (default: the whole WRAM/VRAM/PRAM
window, so OBJ/BG VRAM loads are what shows). Each hit names the PC that programmed
the channel, its registers, and the recent distinct caller PCs. mGBA's Python API
has no DMA watchpoint, hence the stepping; keep the window narrow (steps ~1.5k/frame).
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools"))
import mgba_env  # noqa: F401,E402  (boot seam: sys.path + LD_PRELOAD re-exec at import)
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB  # noqa: E402
from mgba import log as _log  # noqa: E402
import mgba.core  # noqa: E402

_log.silence()
from mgba_run import KEYS, plan_of  # noqa: E402

NAMES = "r0 r1 r2 r3 r4 r5 r6 r7 r8 r9 sl fp ip sp lr pc".split()
# (name, SAD, DAD, LEN, CNT) byte offsets in io
CHANNELS = (("DMA0", 0x0B0, 0x0B4, 0x0B8, 0x0BA),
            ("DMA1", 0x0BC, 0x0C0, 0x0C4, 0x0C6),
            ("DMA2", 0x0C8, 0x0CC, 0x0D0, 0x0D2),
            ("DMA3", 0x0D4, 0x0D8, 0x0DC, 0x0DE))


def run_to(route, rom_path, to_frame=None, pokes=()):
    core = mgba.core.load_path(rom_path)
    core.reset()
    n = 0
    for span, keys in plan_of(route):
        if to_frame is not None and n >= to_frame:
            return core, n
        mask = 0
        for k in keys.split("|"):
            if k in KEYS:
                mask |= 1 << getattr(core, KEYS[k])
        for _ in range(span):
            if n >= to_frame:
                return core, n
            core.set_keys(raw=mask)
            core.run_frame()
            n += 1
            for fr, ad, val, w in pokes:
                if fr == n:
                    mgba_env.poke(core, ad, val, w)
        core.set_keys(raw=0)
    return core, n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--route", required=True)
    ap.add_argument("--from", dest="frm", type=int, required=True)
    ap.add_argument("--to", dest="to", type=int, required=True)
    ap.add_argument("--dest", default="0x60000000:0x60018000",
                    help="LO:HI byte range a DAD must fall in to be reported")
    ap.add_argument("--ctx", type=int, default=20)
    ap.add_argument("--regs-each", action="store_true", help="print regs on every hit")
    ap.add_argument("--poke", action="append", default=[])
    a = ap.parse_args()

    lo, hi = [int(x, 0) for x in a.dest.split(":")]
    rom = open(a.rom, "rb").read()
    pokes = [(fr, ad, val, w) for fr, ad, val, w in mgba_env.parse_pokes(a.poke)]
    core, frame = run_to(a.route, a.rom, to_frame=a.frm, pokes=pokes)
    print("ran %d frames, stepping to f=%d, dest window %08X-%08X"
          % (frame, a.to, lo, hi), flush=True)

    io16 = core.memory.io.u16   # live view at BYTE offsets (see ppu_regs.py)
    dis = Cs(CS_ARCH_ARM, CS_MODE_THUMB)

    def snap():
        out = {}
        for name, sad, dad, ln, cnt in CHANNELS:
            hi_lo = lambda o: io16[o] | (io16[o + 2] << 16)
            out[name] = (hi_lo(sad), hi_lo(dad), io16[ln])
        return out

    prev = snap()
    trace = []
    step = 0
    while core.frame_counter < a.to and step < 4_000_000:
        core.step()
        step += 1
        pc = core.cpu.pc & 0xFFFFFF
        cur = snap()
        if cur == prev:
            trace.append(pc)
            continue
        for name in cur:
            if cur[name] == prev[name]:
                continue
            sad, dad, ln = cur[name]
            if not (lo <= dad <= hi):
                continue
            ins = next(dis.disasm(rom[pc:pc + 4], pc), None)
            seen, uniq = set(), []
            for p in reversed(trace[-a.ctx * 8:]):
                if p not in seen:
                    seen.add(p)
                    uniq.append("%06X" % p)
            print("f=%s step=%d %s SAD=%08X DAD=%08X LEN=%04X  pc %06X: %s"
                  % (core.frame_counter, step, name, sad, dad, ln, pc,
                     ("%s %s" % (ins.mnemonic, ins.op_str)) if ins else "?"), flush=True)
            if a.regs_each:
                print("      " + " ".join("%s=%08X" % (n, core.cpu.gprs[i] & 0xFFFFFFFF)
                                          for i, n in enumerate(NAMES)))
            print("      callers(newest): " + " ".join(uniq[:a.ctx]), flush=True)
        prev = cur
        trace.append(pc)
    print("stepped %d steps, f=%s" % (step, core.frame_counter))


if __name__ == "__main__":
    main()
