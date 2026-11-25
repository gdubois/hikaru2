#!/usr/bin/env python3
"""Log the DMA jobs armed by the tile runner at 0x80037xx, with source bytes.

    python3 tools/hg03_dma.py ROM --route ROUTE --frame F [--steps N]

Single-steps from the start of frame F. The runner programs DMA3 directly
(0x80037AC -> DMA3SAD, 0x80037D4 -> DMA3DAD, 0x80037E0 -> DMA3CNT), so each
store emits one job. Source and destination bytes are dumped so the transform
(or its absence) can be checked against a VRAM dump.
"""
import argparse
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
from hg03_trace import run  # noqa: E402
from mgba.gba import Memory  # noqa: E402

STORES = {0x37AC: "sad", 0x37D4: "dad", 0x37E0: "cnt"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--steps", type=int, required=True,
                    help="instruction steps after --frame")
    ap.add_argument("--route", required=True)
    ap.add_argument("--frame", type=int, required=True)
    ap.add_argument("--dump", type=int, default=64, help="source bytes per job")
    a = ap.parse_args()
    core, n = run(a.route, a.rom, to_frame=a.frame)
    print("frame", n)
    ewram = Memory(core._core, 0x40000, 0x2000000)
    job = {}
    seen = 0

    def emit(src, dst, cnt):
        nonlocal seen
        width = {0: 4, 1: 2, 2: 2, 3: 4}[(cnt >> 4) & 3]
        nbytes = (cnt & 0x3FFF or 0x10000) * width
        if 0x2000000 <= src < 0x2040000:
            w, base = ewram, 0x2000000
        elif 0x800000 <= src < 0x8800000:
            w, base = core.memory.rom, 0x800000
        else:
            w, base = None, 0
        data = w.u8[src - base:src - base + a.dump] if w else []
        print("job %d SAD=%07X DAD=%07X CNT=%04X bytes=%d width=%d C2K=%d "
              "src=%s" % (seen, src, dst, cnt, nbytes, width, (cnt >> 5) & 3,
                          " ".join("%02X" % b for b in data)))
        seen += 1

    for _ in range(a.steps):
        core.step()
        pc = core.cpu.pc & 0xFFFFFF
        slot = STORES.get(pc)
        if not slot:
            continue
        val = core.cpu.gprs[0] & 0xFFFFFF
        job[slot] = val
        if slot != "cnt":
            continue
        cnt = core.cpu.gprs[0] & 0xFFFF
        src, dst = job.get("sad", 0), job.get("dad", 0)
        job = {}
        emit(src, dst, cnt)


if __name__ == "__main__":
    main()
