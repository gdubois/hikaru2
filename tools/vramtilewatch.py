#!/usr/bin/env python3
"""vramtilewatch.py - run a route and report frames where ROM art tiles land in VRAM.

ROM art in this game is chunky 4bpp; VRAM holds GBA planar 4bpp, so a byte search of
ROM against VRAM never hits (`mgba_run.py --find` misses converted assets). This converts
the requested ROM tile range to planar first, then watches every frame of a cold route
run and prints each VRAM offset where one of the distinctive tiles appears - cheap proof
that an asset was loaded, e.g. the rank-up banner at 0x4FFF04 / 0x4FFB04.

  LD_PRELOAD=tools/mgba-build/mgba-shim.so python3 tools/vramtilewatch.py ROM \
      --route tools/routes/rankup.txt --frames 20000 --sig 0x4FFF04:0x800 \
      --shot 12345 --shot-out work/gfx/p39/watch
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
from mgba import ffi  # noqa: E402

sys.path.insert(0, TOOLS)
from gbagfx import decode, encode  # noqa: E402
from mgba_run import KEYS, plan_of  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--route", required=True)
    ap.add_argument("--frames", type=int, required=True)
    ap.add_argument("--sig", default="0x4FFF04:0x800",
                    help="ROM OFF:LEN chunky-4bpp art block to watch (default rankup1)")
    ap.add_argument("--tiles", type=int, default=3, help="distinctive tiles to search")
    ap.add_argument("--shot", default="", help="comma list of extra frames to shoot")
    ap.add_argument("--shot-out", default="work/qa/mgba")
    ap.add_argument("--sav", help="SRAM save file to load before the run "
                    "(seed stats with tools/mgba_sav.py)")
    ap.add_argument("--poke-each", action="append", default=[], dest="poke_each",
                    help="FROM:ADDR:VAL[:W] written every frame from FROM on "
                    "(IWRAM/EWRAM only)")
    a = ap.parse_args()

    rom = open(a.rom, "rb").read()
    off, ln = (int(x, 0) for x in a.sig.split(":"))
    sigs = []
    for t in range(off, off + ln, 32):
        px = decode("chunky", rom[t:t + 32])
        if len(set(px)) >= 3:  # skip flat/solid tiles: they collide everywhere
            sigs.append((t, encode("gba", px)))
        if len(sigs) >= a.tiles:
            break
    if not sigs:
        raise SystemExit(f"no distinctive tiles in {a.sig}")

    core = mgba.core.load_path(a.rom)
    core.reset()
    if a.sav:
        sram = core.memory.sram
        data = open(a.sav, "rb").read()
        for i, b in enumerate(data):
            sram.u8[i] = b
        print("loaded %s into SRAM (%d bytes)" % (a.sav, len(data)), flush=True)
    fb = mgba.image.Image(*core.desired_video_dimensions())
    core.set_video_buffer(fb)
    core.reset()
    vram = ffi.buffer(core._native.video.vram, 0x20000)
    shots = {int(x, 0) for x in a.shot.split(",") if x.strip()}
    os.makedirs(a.shot_out, exist_ok=True)
    tag = "".join(c if c.isalnum() else "_" for c in os.path.basename(a.rom))

    def shoot(frame):
        p = os.path.join(a.shot_out, f"{tag}_f{frame:06d}.png")
        fb.to_pil().convert("RGB").save(p)
        print(f"shot f={frame} -> {p}", flush=True)

    pokes = []
    for s in a.poke_each:
        pf, ad, v, *w = [int(x, 0) for x in s.split(":")]
        pokes.append((pf, ad, v, w[0] if w else 4))

    def poke(ad, v, w):
        mem = core.memory
        seg, off = ((mem.iwram, ad & 0xFFFF) if (ad >> 24) & 0xFF == 3
                    else (mem.wram, ad & 0x1FFFF))
        getattr(seg, "u%d" % (w * 8))[off // w] = v

    frame = 0
    hits = []
    for span, keys in plan_of(a.route):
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
            for pf, ad, v, w in pokes:
                if frame >= pf:
                    poke(ad, v, w)
            buf = vram[:]
            for rom_off, sig in sigs:
                if sig in buf:
                    pos = buf.index(sig)
                    key = (rom_off, pos)
                    if key not in {h[:2] for h in hits}:
                        where = ("OBJ tile %d" % ((pos - 0x10000) // 32)
                                 if pos >= 0x10000 else "BG/chr %04X" % pos)
                        hits.append((rom_off, pos, frame))
                        print(f"f={frame} rom {rom_off:06X} -> vram {pos:05X} ({where})",
                              flush=True)
                        shots.add(frame + 1)
            if frame in shots:
                shots.discard(frame)
                shoot(frame)
        core.set_keys(raw=0)
    print(f"ran {frame} frames | {len(hits)} tile hits")


if __name__ == "__main__":
    main()
