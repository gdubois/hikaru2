#!/usr/bin/env python3
"""Locate on-screen art the blunt way: blank one ROM window, cold-boot, diff the frame.

    python3 tools/mgba_sweep.py "build/Hikaru no Go (English).gba" \
        --route tools/routes/options.txt --shot 5500 [--from 0 --to 0x200000 --step 0x2000]

One cold boot per window, so this is the slow fallback: it finds art whose bytes are
compressed or shared with code (a nibble sentinel would destroy those), but a whole-ROM
8 KB sweep costs minutes. For raw tile art use tools/sentinel.py, which maps 15
windows per boot and names the exact screen box of each.

Each window that changes the frame is printed with a changed-pixel count and the diff
bbox; code windows show up as whole-frame garbage, art windows as a small bbox. The ROM
is copied under work/gfx so no .sav sits beside it (SRAM autoload would change the boot).
"""
from __future__ import annotations

import argparse
import os
import sys

import numpy as np
from PIL import Image, ImageChops

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mgba_run import Session, plan_of  # noqa: E402


def main() -> int:
    """Diff one frame against a base run for every window in the range."""
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--route", required=True)
    ap.add_argument("--shot", type=int, required=True)
    ap.add_argument("--frames", type=int, help="cap on frames run (default: the route)")
    ap.add_argument("--from", dest="frm", type=lambda x: int(x, 0), default=0)
    ap.add_argument("--to", dest="to", type=lambda x: int(x, 0), default=0)
    ap.add_argument("--step", type=lambda x: int(x, 0), default=0x2000)
    ap.add_argument("--set", dest="fill", type=lambda x: int(x, 0), default=0)
    ap.add_argument("--out", help="save the base frame PNG here")
    args = ap.parse_args()

    rom = bytearray(open(args.rom, "rb").read())
    to = args.to or len(rom)
    plan = plan_of(args.route)
    os.makedirs("work/gfx", exist_ok=True)
    tmp = f"work/gfx/sweep_tmp_{os.getpid()}.gba"  # unique, so sweeps can run at once

    with open(tmp, "wb") as handle:
        handle.write(rom)
    base = shot(tmp, plan, args.shot, args.frames)
    repeat = shot(tmp, plan, args.shot, args.frames)
    print(f"route {args.route}: cold boot reproducible, "
          f"{int((np.asarray(base) != np.asarray(repeat)).any(axis=2).sum())} px differ",
          flush=True)

    if args.out:
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        base.save(args.out)

    for off in range(args.frm, to, args.step):
        patched = bytearray(rom)
        patched[off:off + args.step] = bytes([args.fill]) * args.step
        with open(tmp, "wb") as handle:
            handle.write(patched)
        try:
            img = shot(tmp, plan, args.shot, args.frames)
        except RuntimeError:  # header/vectors zeroed: the ROM will not even load
            print(f"0x{off:06X} +0x{args.step:-6X} LOAD FAILED", flush=True)
            continue
        box = ImageChops.difference(base, img).getbbox()
        if box:
            changed = int((np.asarray(base) != np.asarray(img)).any(axis=2).sum())
            print(f"0x{off:06X} +0x{args.step:-6X} {changed:6d} px  bbox {box}", flush=True)
    return 0


def shot(rom: str, plan: list[tuple[int, str]], frame: int,
         stop: int | None = None) -> Image.Image:
    """Cold-boot ROM and return the screenshot at FRAME, capped at STOP frames."""
    return next(Session(rom, plan).run([frame], stop=stop)).image


if __name__ == "__main__":
    sys.exit(main())
