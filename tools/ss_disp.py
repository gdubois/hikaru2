#!/usr/bin/env python3
"""ss_disp.py - print DISPCNT / BG control+scroll / WIN registers from a warped state.

The looker side of the savestate bridge: which BG layer draws where, with what map
base and scroll, so a screen's map cells can be decoded from a vramfull dump.

    LD_PRELOAD=tools/mgba-build/mgba-shim.so python3 tools/ss_disp.py ROM STATE --frame F
"""
from __future__ import annotations
import argparse

from mgba_run import Session, plan_of

REGS = [
    (0x000, "DISPCNT"),
    (0x008, "BG0CNT"), (0x010, "BG0HOFS"), (0x012, "BG0VOFS"),
    (0x00A, "BG1CNT"), (0x014, "BG1HOFS"), (0x016, "BG1VOFS"),
    (0x00C, "BG2CNT"), (0x018, "BG2HOFS"), (0x01A, "BG2VOFS"),
    (0x00E, "BG3CNT"), (0x01C, "BG3HOFS"), (0x01E, "BG3VOFS"),
    (0x0A0, "WIN0H"), (0x0A2, "WIN0V"),
    (0x0A4, "WIN1H"), (0x0A6, "WIN1V"),
    (0x0A8, "WININ"), (0x0AA, "WINOUT"),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("state")
    ap.add_argument("--frame", type=int, default=1)
    a = ap.parse_args()
    run = Session(a.rom, [(a.frame, "-")], a.state)
    for frame in run.run([a.frame]):
        io = run.core.memory.io.u16
        for addr, name in REGS:
            print(f"{name:8s} {io[addr]:04X}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
