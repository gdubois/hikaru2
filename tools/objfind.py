#!/usr/bin/env python3
"""objfind.py - which frames paint which ROM canvases, and where on screen.

objmap.py answers this for ONE frame and spends ~7 s rebuilding the whole-ROM tile
pool each time; this indexes the canvases you name instead, so a whole sweep of
frame dumps (the shared-users question: is this word's art DMA'd on another
screen too?) runs in a second.

    objfind.py ROM 0x4F0444+0x400:対局,0x4EF7A4+0x100:OFF FRAME_DIR ...
    objfind.py ROM 0x4EF7A4+0x100:OFF --dupes        (copies + painted spans)

A frame directory is any directory holding fNNNNN_vram.bin / _oam.bin pairs (what
tools/mgba_snap.py writes). Each canvas is matched when one OBJ's tile sequence
(row-major inside the shape, GBA rule) equals its bytes verbatim, so byte-identical
duplicate canvases print as the same row - which is the point: the art has to be
written at every offset whose row list is non-empty. --dupes answers the other half
of the shared-art question: every byte-identical copy of each canvas in the ROM,
marked when an English stage already writes over it.
"""
import os
import sys

# (attr0 shape bits, attr1 size bits) -> (w, h); GBATEK sprites.md (as objmap.py)
SIZES = {(0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64),
         (1, 0): (16, 8), (1, 1): (32, 8), (1, 2): (32, 16), (1, 3): (64, 32),
         (2, 0): (8, 16), (2, 1): (8, 32), (2, 2): (16, 32), (2, 3): (32, 64)}


def tiles_of(vram, oam):
    """[(obj#, x, y, w, h, pal, prio, block bytes)] for every visible OBJ."""
    out = []
    for i in range(len(oam) // 8):
        a0, a1, a2 = (int.from_bytes(oam[i * 8 + j * 2:i * 8 + j * 2 + 2], "little")
                      for j in (0, 1, 2))
        if not any((a0, a1, a2)):
            continue
        w, h = SIZES.get(((a0 >> 14) & 3, (a1 >> 14) & 3), (0, 0))
        if (a0 >> 8) & 1 and (a0 >> 9) & 1:               # rotation + double size
            w, h = w * 2, h * 2
        if (a1 & 0x1FF) >= 240 or (a0 & 0xFF) >= 160 or not w:
            continue
        bpp8 = (a1 >> 12) & 1
        step = 0x40 if bpp8 else 0x20
        cols = w // 8
        wins = [0x10000 + ((a2 & 0x3FF) + ry * cols + rx) * step
                for ry in range(h // 8) for rx in range(cols)]   # row-major in shape
        block = b"".join(vram[w:w + step] for w in wins)
        out.append((i, a1 & 0x1FF, a0 & 0xFF, w, h, (a2 >> 10) & 3, (a2 >> 12) & 3, block))

    return out




def main():
    dupes = "--dupes" in sys.argv[1:]
    rom_path, specs, *dirs = [a for a in sys.argv[1:] if a != "--dupes"]
    rom = open(rom_path, "rb").read()
    canvases = []
    for spec in specs.split(","):
        rng, _, name = spec.partition(":")
        off, ln = rng.split("+") if "+" in rng else (rng, "0x100")
        start = int(off, 0)
        canvases.append((start, start + int(ln, 0), rom[start:start + int(ln, 0)],
                         name or "?"))
    if dupes:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from textindex import stage_runs
        patches = os.path.join(os.path.dirname(os.path.dirname(
            os.path.abspath(__file__))), "patches")
        stages = sorted(f for f in os.listdir(patches) if f.endswith(".tsv"))
        spans = [(a, b, s) for s in stages
                 for a, b in stage_runs(os.path.join("patches", s))]
        print("%-16s %s" % ("canvas", "byte-identical copies (bracket = already painted)"))
        for start, end, want, name in canvases:
            ln, hits = end - start, []
            at = 0
            while True:
                at = rom.find(want, at)
                if at < 0:
                    break
                if at != start:
                    hit = [s for a, b, s in spans if a <= at and at + ln <= b]
                    hits.append("%s%s" % (hex(at), " [%s]" % hit if hit else ""))
                at += 1
            print("%-16s %s  %s" % ("0x%X+0x%X" % (start, end - start),
                                    ", ".join(hits) or "none", name))
        return 0

    frames = []
    for d in dirs:
        for f in sorted(os.listdir(d)):
            if f.endswith("_vram.bin"):
                p = os.path.join(d, f)
                if os.path.exists(p[:-9] + "_oam.bin"):
                    frames.append(p[:-9])
    rows = {start: [] for start, _, _, _ in canvases}
    for base in frames:
        vram = open(base + "_vram.bin", "rb").read()
        oam = open(base + "_oam.bin", "rb").read()
        for n, x, y, w, h, pal, prio, block in tiles_of(vram, oam):
            for start, end, want, _ in canvases:
                if block == want:
                    rows[start].append((x, y, w, h, pal,
                                        os.path.relpath(base, "work/gfx")))
    print("%-16s %s" % ("canvas", "OBJ boxes painting it: box size pal [frames]"))
    for start, end, _, name in canvases:
        groups = {}
        for x, y, w, h, pal, tag in rows[start]:
            groups.setdefault((x, y, w, h, pal), set()).add(tag)
        print("%-16s %s  %s" % ("0x%X+0x%X" % (start, end - start),
                                " | ".join("(%d,%d) %dx%d pal%d [%s]"
                                          % (k + (",".join(sorted(v)),))
                                          for k, v in sorted(groups.items()))
                                or "-", name))
    return 0


if __name__ == "__main__":
    sys.exit(main())
