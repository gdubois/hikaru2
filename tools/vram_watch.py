#!/usr/bin/env python3
"""Log every instruction that writes a VRAM window in one frame: the composer.

    python3 tools/vram_watch.py ROM --route ROUTE --win ADDR:LEN [--ref vram.bin]
        [--at FRAME] [--max-steps N] [--regs-each]

Finds the first frame in which VRAM window ADDR:LEN equals the same window in
REF (default: a dump given as REF file), then re-runs to the previous frame and
single-steps, printing every PC that changes a byte in the window, the byte
ranges it touched, and the registers at its first write. PCs are printed as ROM
file offsets (0x08000000 stripped).
"""
import argparse
import os
import sys
from capstone import CS_ARCH_ARM, CS_MODE_THUMB, Cs

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools"))
import mgba_env  # noqa: F401,E402  (boot seam: sys.path + the LD_PRELOAD re-exec at import, before the bindings)
from mgba import log as _log  # noqa: E402
import mgba.core  # noqa: E402

_log.silence()
from mgba_run import KEYS, plan_of  # noqa: E402
from mgba_env import poke as poke32  # noqa: E402


def run_to(route, rom_path, stop_frame=None, region="vram", pokes=None):
    core = mgba.core.load_path(rom_path)
    core.reset()
    n = 0
    for span, keys in plan_of(route):
        mask = 0
        for k in keys.split("|"):
            if k in KEYS:
                mask |= 1 << getattr(core, KEYS[k])
        for _ in range(span):
            if stop_frame is not None and n >= stop_frame:
                return core, n
            core.set_keys(raw=mask)
            core.run_frame()
            n += 1
            if pokes and n in pokes:
                for paddr, pval in pokes[n]:
                    poke32(core, paddr, pval)
        core.set_keys(raw=0)
    return core, n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--route", required=True)
    ap.add_argument("--win", required=True, help="byte ADDR:LEN inside VRAM")
    ap.add_argument("--ref", help="VRAM dump to compare against (default ROM-built shot)")
    ap.add_argument("--at", type=int, help="skip the search: single-step frame AT-1")
    ap.add_argument("--max-steps", type=int, default=200000)
    ap.add_argument("--regs-each", action="store_true", help="print regs on every PC")
    ap.add_argument("--poke", action="append", default=[],
                    help="FRAME:ADDR:VAL applied after that frame's render")
    a = ap.parse_args()
    from mgba_env import parse_pokes, poke as do_poke
    pokes = {}
    for fr, addr, val, _w in parse_pokes(a.poke):
        pokes.setdefault(fr, []).append((addr, val))

    addr, ln = [int(x, 0) for x in a.win.split(":")]
    ref = open(a.ref, "rb").read()
    want = ref[addr:addr + ln]
    rom = open(a.rom, "rb").read()

    frame = a.at
    if frame is None:
        core = mgba.core.load_path(a.rom)
        core.reset()
        view = core.memory.vram.u8
        frame, matched = 0, False
        for span, keys in plan_of(a.route):
            mask = 0
            for k in keys.split("|"):
                if k in KEYS:
                    mask |= 1 << getattr(core, KEYS[k])
            for _ in range(span):
                core.set_keys(raw=mask)
                core.run_frame()
                frame += 1
                if pokes and frame in pokes:
                    for paddr, pval in pokes[frame]:
                        poke32(core, paddr, pval)
                if bytes(bytearray(view[addr:addr + ln])) == want:
                    matched = True
                    break
            core.set_keys(raw=0)
            if matched:
                break
        if not matched:
            print("window never matched in %d frames" % frame)
            return
        print("window match first at frame %d" % frame, flush=True)

    core, _ = run_to(a.route, a.rom, stop_frame=frame - 1, pokes=pokes)
    view = core.memory.vram.u8
    before = bytes(bytearray(view[addr:addr + ln]))
    writers = {}
    dis = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    for step in range(a.max_steps):
        core.step()
        pc = core.cpu.pc & 0x0FFFFFFF
        now = bytes(bytearray(view[addr:addr + ln]))
        if now != before:
            diff = [i for i in range(ln) if now[i] != before[i]]
            w = writers.setdefault(pc, {"n": 0, "lo": diff[0], "hi": diff[-1],
                                        "first": None})
            w["n"] += 1
            w["lo"] = min(w["lo"], diff[0])
            w["hi"] = max(w["hi"], diff[-1])
            if w["first"] is None or a.regs_each:
                g = core.cpu.gprs
                w["first"] = " ".join("%08X" % (core.cpu.gprs[i] & 0xFFFFFFFF)
                                      for i in range(16))
            before = now
        if now == want:
            break
    print("stopped after %d steps (frame %d window matched=%s)"
          % (step + 1, frame, before == want))
    for pc in sorted(writers, key=lambda p: -writers[p]["n"]):
        w = writers[pc]
        ins = next(dis.disasm(rom[pc:pc + 4], pc), None)
        print("pc %06X %-22s writes %4d  vram %05X-%05X"
              % (pc, "%s %s" % (ins.mnemonic, ins.op_str) if ins else "?",
                 w["n"], addr + w["lo"], addr + w["hi"]))
        print("      r0-r15: %s" % w["first"])


if __name__ == "__main__":
    main()
