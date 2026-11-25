#!/usr/bin/env python3
"""scratch: decode the four BG maps over the free-play side panel from a warped state."""
import os, sys
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mgba_run import Session, ffi

IO = 0x04000000
SIZES = {0: (256, 256), 1: (512, 256), 2: (512, 511 + 1), 3: (1024, 1024)}
CBASE = {0: 0, 1: 0x4000, 2: 0x8000, 3: 0xC000}
rom = open("build/Hikaru no Go (English).gba", "rb").read()
jp = open("rom/Hikaru no Go (Japan).gba", "rb").read()
pool = defaultdict(list)
for src, tag in ((jp, "jp"), (rom, "en")):
    for off in range(len(src) - 31):
        blk = src[off:off + 32]
        if blk.strip(b"\0"):
            pool[blk].append((tag, off))
s = Session("build/Hikaru no Go (English).gba", [(21, "-")],
            state="save_states/freeplay_side.raw.ss0")
frame = next(s.run([20], regions=("vramfull",)))
v = frame.memory["vramfull"]
u16 = s.core.memory.u16
print("DISPCNT %04X" % u16[IO])
for bg in range(4):
    cnt = u16[IO + 0x08 + 2 * bg]
    cb = CBASE[cnt >> 2 & 3]
    mb = 0x18000 + (cnt >> 8 & 3) * 0x800
    sx, sy = SIZES[cnt >> 14 & 3]
    hofs = u16[IO + 0x10 + 4 * bg] & 511
    vofs = u16[IO + 0x12 + 4 * bg] & 511
    print("BG%d CNT %04X char %05X map %05X size %dx%d scroll(%d,%d) bpp %d en %d"
          % (bg, cnt, cb, mb, sx, sy, hofs, vofs, bool(cnt & 0x20),
             bool(u16[IO] >> (6 + bg) & 1)))
    for py in range(72, 112, 8):
        row = ((py + vofs) % sy) // 8
        line = []
        for px in range(176, 240, 8):
            col = ((px + hofs) % sx) // 8
            e = int.from_bytes(v[mb + 0x20 * row + 2 * col:mb + 0x20 * row + 2 * col + 2], "little")
            idx = e & 0x3FF
            blk = v[cb + idx * 0x20:cb + idx * 0x20 + 0x20]
            hits = pool.get(blk, [])[:2]
            line.append("%03X%s%sp%d%s" % (idx, "h" if e >> 10 & 1 else "", "v" if e >> 9 & 1 else "",
                                           e >> 12,
                                           "@" + ",".join("%s:%s" % (t, hex(o)) for t, o in hits) if hits else "?"))
        print("  y%-3d %s" % (py, " ".join(line)))
