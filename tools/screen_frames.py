#!/usr/bin/env python3
"""screen_frames.py - the reachable-screen probe battery: VRAM + palette + OAM + display
registers + a shot at every canonical frame of every screen in tools/qa_tour.py SCREENS.

    python3 -X utf8 tools/screen_frames.py ROM [--only name,...] [--out tools/probes]

One cold boot per screen, driven by mgba_run's Session, snapshotting each proven frame:
<out>/<screen>/fNNNNNN_{vramfull,palette,oam}.bin, the frame's shot, and fNNNNNN_regs.tsv
(DISPCNT, the four BGCNT/BGOFS pairs, MOSAIC) read through the `io.u16` view. They are a
reference record only: the view can return tile data instead of a register at some frames,
and the BG layer decode is ppu_regs.py/regscan.py/ss_disp.py's job - screen_crops.py proves
what is displayed from the shot's pixels instead.
`vramfull` (0x20000) is the CPU-side `vram` region (0x18000, BG/OBJ maps at the standard
GBA offsets) zero-padded - live at every frame (pass 130).
tools/screen_attribute.py / screen_crops.py read the dumps afterwards;
keep the dumps and this driver (AGENTS.md: never delete a probe).
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools"))
from mgba_env import parse_pokes, poke  # noqa: E402  (boot seam: sys.path + LD_PRELOAD)
from mgba_run import Session, plan_of                  # noqa: E402
from qa_tour import tour                               # noqa: E402  the one screen table

REGIONS = ("vramfull", "palette", "oam")
# DISPCNT, BGCNT0-3, BGxOFS (x,y per layer), MOSAIC - GBATEK display.md
DISP_REGS = [0x0000, 0x0008, 0x000A, 0x000C, 0x000E, 0x0010, 0x0012, 0x0014, 0x0016,
             0x0018, 0x001A, 0x001C, 0x001E, 0x004C]
DISP_NAMES = ["DISPCNT", "BGCNT0", "BGCNT1", "BGCNT2", "BGCNT3", "BG0OFSX", "BG0OFSY",
              "BG1OFSX", "BG1OFSY", "BG2OFSX", "BG2OFSY", "BG3OFSX", "BG3OFSY", "MOSAIC"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--only", help="comma list of SCREENS names")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                  "probes"))
    a = ap.parse_args()
    for name, route, shots, pokes in tour(a.only.split(",") if a.only else None):
        out = os.path.join(a.out, name)
        os.makedirs(out, exist_ok=True)
        poke_at = {}
        for fr, addr, val, w in parse_pokes(pokes):
            poke_at.setdefault(fr, []).append((addr, val, w))
        want = sorted(set(shots) | set(poke_at))
        plan = plan_of(route)
        idle = want[-1] - sum(span for span, _ in plan)
        if idle > 0:
            plan.append((idle, "-"))          # shots may trail the route's last keypress
        run = Session(a.rom, plan)
        got = set()
        for fr in run.run(want, REGIONS):
            for addr, val, w in poke_at.get(fr.number, ()):
                poke(run.core, addr, val, w)
            got.add(fr.number)
            tag = "%s/f%06d" % (out, fr.number)
            fr.image.save(tag + ".png")
            for reg in REGIONS:
                open("%s_%s.bin" % (tag, reg), "wb").write(fr.memory[reg])
            with open(tag + "_regs.tsv", "w", encoding="utf-8") as fh:
                for reg, label in zip(DISP_REGS, DISP_NAMES):
                    fh.write("%s\t0x%04X\n" % (label, run.core.memory.io.u16[reg]))
        missing = [f for f in want if f not in got]
        print("%-19s f%s %s" % (name, " ".join(str(f) for f in shots),
                                "ok" if not missing else "MISSING %s" % missing), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
