#!/usr/bin/env python3
"""Who copies an HG type-03 colour ramp into palette RAM? Instruction-trace it.

    python3 tools/hg03_trace.py ROM --route ROUTE --blob OFF [--at PALADDR] [--idx N]

Runs the route frame by frame until palette byte address PALADDR holds the
container's payload colour N (default: the container's 9th colour). It then
re-runs to the previous frame and single-steps, printing the instruction that
makes the palette entry take the value and the PCs around it.
"""
import argparse
import glob
import os
import struct
import sys
from capstone import CS_ARCH_ARM, CS_MODE_THUMB, Cs  # noqa: E402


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
from hg03 import containers  # noqa: E402
from mgba_run import KEYS, plan_of  # noqa: E402


def run(route, rom, to_frame=None, watch=None, want=None, region="palette"):
    """Cold-boot ROM, follow ROUTE, stop at a frame/instruction condition."""
    core = mgba.core.load_path(rom)
    core.reset()
    n = 0
    for span, keys in plan_of(route):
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
            if watch is not None and getattr(core.memory, region).u16[watch] == want:
                return core, n
        core.set_keys(raw=0)
    return core, n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--route", required=True)
    ap.add_argument("--blob", help="container offset in ROM (palette-ramp mode)")
    ap.add_argument("--at", type=lambda x: int(x, 0), default=None,
                    help="palette byte address to watch (default blob dest guess 0)")
    ap.add_argument("--idx", type=int, default=8, help="payload colour index")
    ap.add_argument("--watch", help="u16 at REGION:ADDR to watch (e.g. vram:0xE1C0)")
    ap.add_argument("--ref", help="dump file the watched value is read from")
    ap.add_argument("--max-steps", type=int, default=400000)
    a = ap.parse_args()

    rom = open(a.rom, "rb").read()
    if a.watch:
        region, at = a.watch.split(":")
        at = int(at, 0)
        want = struct.unpack_from("<H", open(a.ref, "rb").read(), at)[0]
    else:
        region = "palette"
        off = int(a.blob, 0)
        _, _, _, h = next(c for c in containers(rom) if c[0] == off)
        want = struct.unpack_from("<H", rom, off + 16 + 2 * a.idx)[0]
        at = 2 * (a.idx if a.at is None else a.at // 2)

    core, hit = run(a.route, a.rom, watch=at, want=want, region=region)
    print("%s 0x%X == %04X first at frame %s" % (region, at, want, hit))
    if hit is None:
        return
    core, n = run(a.route, a.rom, to_frame=hit - 1, region=region)
    view = getattr(core.memory, region).u16
    pcs, before = [], view[at]
    dis = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    for step in range(a.max_steps):
        core.step()
        pc = core.cpu.pc & 0xFFFFFF
        now = view[at]
        if now == want and before != want:
            code = rom[pc:pc + 4] if pc < len(rom) else b""
            ins = next(dis.disasm(code, pc), None)
            print("%s 0x%X took %04X at step %d, executed by %06X: %s"
                  % (region, at, want, step, pc,
                     "%s %s" % (ins.mnemonic, ins.op_str) if ins else "?"))
            print("PCs in the last 30 steps:", " ".join("%06X" % p for p in pcs[-30:]))
            dump_dma(core)
            return
        before = now
        pcs.append(pc)
    print("%s not written in %d steps of frame %d" % (region, a.max_steps, hit))


def dump_dma(core):
    """Print the GBA DMA registers and a sample of the DMA3 source bytes."""
    io = core.memory.io.u16
    for ch, base in enumerate((0xB0, 0xC0, 0xD0, 0xE0)):
        sad = io[base] | (io[base + 1] << 16)
        dad = io[base + 2] | (io[base + 3] << 16)
        cnt = io[base + 4] | (io[base + 5] << 16)
        if cnt:
            print("DMA%d SAD=%07X DAD=%07X CNT=%04X len=%d %s"
                  % (ch, sad, dad, cnt, cnt & 0x3FFF or 0x10000,
                     "C2K" if cnt & 0x60 else ""))
    sad = io[0xE0] | (io[0xE1] << 16)
    if 0x2000000 <= sad < 0x2040000:
        src = core.memory.wram.u8[sad - 0x2000000:sad - 0x2000000 + 96]
    elif 0x8000000 <= sad < 0x8800000:
        src = core.memory.rom.u8[sad - 0x8000000:sad - 0x8000000 + 96]
    else:
        src = []
    print("DMA3 src bytes:", " ".join("%02X" % b for b in src))


if __name__ == "__main__":
    main()
