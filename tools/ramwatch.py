#!/usr/bin/env python3
"""ramwatch.py - log every frame where a RAM window changes during a route.

  LD_PRELOAD=$PWD/tools/mgba-build/mgba-shim.so python3 tools/ramwatch.py ROM \
      --route tools/routes/win9_record.txt --frames 44000 \
      --addr 0x02008780 --len 0x20 [--sav work/gfx/p54/x.sav] [--log work/gfx/p54/rw.log]

--addr is a GBA address (EWRAM 0x02.., IWRAM 0x03..); the window is printed as u32s on every
frame it differs from the previous frame. Cheap way to see which code path owns a struct
without stepping the CPU.
"""
import argparse
import glob
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
for _p in glob.glob(os.path.join(TOOLS, "mgba-build", "python", "lib.*")):
    sys.path.insert(0, _p)

sys.path.insert(0, os.path.join(TOOLS, "shared", "tools"))
import mgba_env  # noqa: F401,E402  (re-execs with mgba-shim.so preloaded; must precede the bindings)
import mgba.core  # noqa: E402
from mgba import log as _log  # noqa: E402

_log.silence()
sys.path.insert(0, TOOLS)
from mgba_run import KEYS, plan_of  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--route", required=True)
    ap.add_argument("--frames", type=int, required=True)
    ap.add_argument("--addr", type=lambda x: int(x, 0), required=True)
    ap.add_argument("--len", dest="ln", type=lambda x: int(x, 0), default=0x20)
    ap.add_argument("--sav")
    ap.add_argument("--log", help="append the change log here")
    a = ap.parse_args()

    core = mgba.core.load_path(a.rom)
    if core is None:
        raise SystemExit(f"mGBA could not load {a.rom}")
    core.reset()
    if a.sav:
        sram = core.memory.sram
        for i, b in enumerate(open(a.sav, "rb").read()):
            sram.u8[i] = b
    mem = off = None
    if 0x02000000 <= a.addr < 0x02040000:
        mem, off = core.memory.wram, a.addr - 0x02000000
    elif 0x03000000 <= a.addr < 0x03008000:
        mem, off = core.memory.iwram, a.addr - 0x03000000
    else:
        raise SystemExit("--addr must be EWRAM or IWRAM")

    def window():
        return [int.from_bytes(mem.u8[off + i:off + i + 4], "little")
                for i in range(0, a.ln, 4)]

    out = open(a.log, "a") if a.log else sys.stdout
    frame, prev = 0, None
    for span, keys in plan_of(a.route):
        if frame >= a.frames:
            break
        mask = 0
        for k in keys.split("|"):
            if k in KEYS:
                mask |= 1 << getattr(core, KEYS[k])
        for _ in range(span):
            if frame >= a.frames:
                break
            core.set_keys(raw=mask)
            core.run_frame()
            frame += 1
            cur = window()
            if cur != prev:
                print("f=%-6d " % frame + " ".join("%08X" % v for v in cur), file=out, flush=True)
                prev = cur
        core.set_keys(raw=0)
    print("ran", frame, "frames", file=out, flush=True)
    if a.log:
        out.close()


if __name__ == "__main__":
    main()
