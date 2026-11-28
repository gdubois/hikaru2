#!/usr/bin/env python3
"""screen_attribute.py - which 4bpp HG records can reach which reachable screen.

    python3 -X utf8 tools/screen_attribute.py ROM [--probes tools/probes]
        [--records work/hgscan2] [--out tools/probes/attribution.tsv]

Reads the probe frames tools/screen_frames.py wrote (one dir per screen,
fNNNNNN_{vramfull,oam}.bin) and matches every non-flat 32B VRAM block of each frame
against the 4bpp HG04/HG05 payloads listed by `--records`/index.tsv (the same record
set adjudication.tsv carries). A payload chunk matches in BOTH forms - the ROM bytes
as they lie (chunky 4bpp) and the planar form the PPU reads (screenprobe's
`transcode`) - because the HG containers store chunky and the DMA transcodes.

A hit says the bytes are IN REACH for that frame, not that the game DMA'd them (the
same candidate caveat as tools/shared/tools/screenprobe.py). For a hit in OBJ VRAM
(0x10000+) the frame's OAM names the object cell reading those tiles, so the row also
carries the union box of the touched cells in px; BG-side hits carry the VRAM address
only (tools/screen_crops.py decides whether a BG screen map actually references them).

Columns: screen  frame  offset  kind  hits  vram_lo  vram_hi  rom_lo  rom_hi  obj_box
"""
import argparse
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(TOOLS, "shared", "tools"))
sys.path.insert(0, TOOLS)
from screenprobe import transcode                     # noqa: E402  chunky32 -> planar32
from hg4bpp_sheets import payload                     # noqa: E402  the HG container grammar
from hgscan import lz77                               # noqa: E402

SIZES = {(0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64),
         (1, 0): (16, 8), (1, 1): (32, 8), (1, 2): (32, 16), (1, 3): (64, 32),
         (2, 0): (8, 16), (2, 1): (8, 32), (2, 2): (16, 32), (2, 3): (32, 64)}


def obj_cells(oam):
    """{vram byte addr: [(cell_x, cell_y, obj_x, obj_y, obj_w, obj_h)]} - one entry per 8x8
    OBJ cell, so a crop can copy exactly the pixels a record paints. 8bpp objects double
    the block, rotation+double-size doubles the shape (GBATEK sprites.md, as objfind.py)."""
    out = {}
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
        step = 0x40 if (a1 >> 12) & 1 else 0x20           # 8bpp objects double the block
        cols = w // 8
        for ry in range(h // 8):
            for rx in range(cols):
                addr = 0x10000 + ((a2 & 0x3FF) + ry * cols + rx) * step
                out.setdefault(addr, []).append(((a1 & 0x1FF) + rx * 8, (a0 & 0xFF) + ry * 8,
                                                 a1 & 0x1FF, a0 & 0xFF, w, h))
    return out


def record_chunks(rom, off, kind, bpp):
    """[(32B chunk as it lies in ROM, rom addr)] for one record's payload."""
    if kind in ("lz4", "lz8"):
        got = lz77(rom, off)
        if not got:
            return []
        data = got[0]
        return [(data[i:i + 32], off) for i in range(0, len(data) - 31, 32)]
    _, spans = payload(rom, off, kind, bpp, 0)
    out = []
    for start, end in spans:
        for i in range(start, end - 31, 32):
            out.append((rom[i:i + 32], i))
    return out


def chunk_index(rom, records, kinds, bpp):
    """{32B block -> {(record offset, rom addr)}} over the dump's records, ROM + planar form."""
    idx = {}
    nrows = 0
    for ln in open(os.path.join(records, "index.tsv"), encoding="utf-8").read().splitlines()[1:]:
        off_s, kind, _blocks, bpp_s, _dec, _png, _note = ln.split("\t")
        if kind not in kinds or int(bpp_s) != bpp:
            continue
        off = int(off_s, 16)
        nrows += 1
        for chunk, addr in record_chunks(rom, off, kind, bpp):
            idx.setdefault(chunk, set()).add((off, addr))
            planar = transcode(chunk)                  # the form the PPU actually reads
            if planar != chunk:
                idx.setdefault(planar, set()).add((off, addr))
    return idx, nrows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--probes", default=os.path.join(TOOLS, "probes"))
    ap.add_argument("--records", default=os.path.join(TOOLS, "..", "work", "hgscan2"),
                    help="the hgscan dump naming the records (index.tsv)")
    ap.add_argument("--out", default=os.path.join(TOOLS, "probes", "attribution.tsv"))
    ap.add_argument("--bpp", type=int, default=4)
    ap.add_argument("--kinds", default="hg04,hg05,lz4,lz8")
    a = ap.parse_args()
    rom = open(a.rom, "rb").read()
    idx, nrows = chunk_index(rom, a.records, a.kinds.split(","), a.bpp)
    print("%d %dbpp records indexed, %d distinct 32B blocks" % (nrows, a.bpp, len(idx)))

    frames, rows = 0, []
    for screen in sorted(os.listdir(a.probes)):
        d = os.path.join(a.probes, screen)
        if not os.path.isdir(d):
            continue
        for name in sorted(os.listdir(d)):
            if not name.endswith("_vramfull.bin"):
                continue
            fr = int(name.split("_")[0][1:])
            vram = open(os.path.join(d, name), "rb").read()
            oam_p = os.path.join(d, "f%06d_oam.bin" % fr)
            cells = obj_cells(open(oam_p, "rb").read()) if os.path.exists(oam_p) else {}
            hits = {}
            for o in range(0, len(vram) - 31, 32):
                b = vram[o:o + 32]
                if b == bytes(32):
                    continue
                for rec, addr in idx.get(b, ()):
                    r = hits.setdefault(rec, [0, o, o, addr, addr, None])
                    r[0] += 1
                    r[1], r[2] = min(r[1], o), max(r[2], o)
                    r[3], r[4] = min(r[3], addr), max(r[3], addr)
                    for cx, cy, *_rest in cells.get(o, ()):
                        box = r[5]
                        x0, y0, x1, y1 = cx, cy, cx + 8, cy + 8
                        if box:
                            x0, y0 = min(x0, box[0]), min(y0, box[1])
                            x1, y1 = max(x1, box[2]), max(y1, box[3])
                        r[5] = (x0, y0, x1, y1)
            frames += 1
            for rec, (n, vlo, vhi, rlo, rhi, box) in sorted(hits.items()):
                rows.append((screen, fr, "0x%06X" % rec, n, "0x%04X" % vlo, "0x%04X" % vhi,
                             "0x%06X" % rlo, "0x%06X" % rhi,
                             "" if not box else "%d,%d,%d,%d" % box))
    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write("screen\tframe\toffset\tkind\thits\tvram_lo\tvram_hi\trom_lo\trom_hi\tobj_box\n")
        for r in rows:
            fh.write("\t".join(str(x) for x in (r[0], r[1], r[2], "4bpp", *r[3:])) + "\n")
    print("%d frames over %d screens; %d records attributed -> %s"
          % (frames, len({r[0] for r in rows}), len({r[2] for r in rows}), a.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
