#!/usr/bin/env python3
"""Find first frame+region where a byte pattern appears in wram/iwram/vram."""
import argparse, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools"))
import mgba_env  # noqa: F401,E402
from mgba import log as _log  # noqa: E402
import mgba.core  # noqa: E402
_log.silence()
from mgba_run import KEYS, plan_of, region_bytes  # noqa: E402
from mgba_env import parse_pokes, poke as poke32  # noqa: E402

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom"); ap.add_argument("--route", required=True)
    ap.add_argument("--ref", required=True, help="file whose bytes at --at:len are the pattern")
    ap.add_argument("--at", type=lambda x: int(x, 0), required=True); ap.add_argument("--len", type=int, required=True)
    ap.add_argument("--poke", action="append", default=[])
    ap.add_argument("--stop", type=int, default=4000)
    a = ap.parse_args()
    ref = open(a.ref, "rb").read()
    pat = ref[a.at:a.at + a.len]
    pokes = {}
    for fr, addr, val, _w in parse_pokes(a.poke):
        pokes.setdefault(fr, []).append((addr, val))
    core = mgba.core.load_path(a.rom); core.reset()
    frame = 0
    for span, keys in plan_of(a.route):
        mask = 0
        for k in keys.split("|"):
            if k in KEYS: mask |= 1 << getattr(core, KEYS[k])
        for _ in range(span):
            if frame >= a.stop: print("not found by", a.stop); return
            core.set_keys(raw=mask); core.run_frame(); frame += 1
            if pokes and frame in pokes:
                for pa, pv in pokes[frame]: poke32(core, pa, pv)
            for region in ("wram", "iwram", "vramfull"):
                buf = region_bytes(core, region)
                idx = buf.find(pat)
                if idx >= 0:
                    print(f"first hit frame {frame} region {region} offset {idx:#x} (len {len(buf)})")
                    return
        core.set_keys(raw=0)
if __name__ == "__main__": main()
