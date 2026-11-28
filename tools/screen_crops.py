#!/usr/bin/env python3
"""screen_crops.py - the exact pixels each attributed 4bpp record paints on a reachable screen.

    python3 -X utf8 tools/screen_crops.py ROM [--probes tools/probes]
        [--records work/hgscan2] [--groups work/hgscan2/groups.tsv]
        [--out tools/probes/_crops] [--zoom 2] [--sheet-w 1400]

The eye pass for the screen-bounded verdicts has to SEE the shipped pixels of a record, and
a shot alone cannot show them: one tile of a 300-tile pool sits inside some other object,
and plate art sits behind the layers. So this finds, per record and frame, the cells the
frame actually displays:

  OBJ side: the frame's OAM says which object cell reads that tile block, so the crop copies
      those 8x8 cells straight out of the SHOT - the pixels as they shipped, palette included.
  Other VRAM hits (the BG char window, or the OBJ window with no object reading them): the
      32B block is re-rendered in every palette bank and looked for in the SHOT as an 8x8
      pixel block (5-bit quantised - the emulator's 5->8-bit scale is not exactly *8). Found
      -> those are its displayed pixels and where they sit; not found -> the art is loaded
      but nothing shows it at this frame. This is deliberately register-free: the BG layer
      decode (BGCNT CBB/SBB, 4 vs 8bpp, mosaic, priority, BGOFS) is NOT readable through
      mGBA's python io view - ppu_regs.py/regscan.py/ss_disp.py own that - and the shot is
      the only thing a player can see anyway. A BG-map reference is still reported, so the
      note can say which map cell mentions the tiles.

Groups whose bytes are in VRAM but that no object and no displayed pixel account for get no
crop and an evidence line saying exactly that.

Outputs in --out: one PNG per group (its displayed pixels, labelled - the same PNG is the
proof crop a `jp-text-unstaged` row cites), packed `sheet_NN.png` montages for the eye pass,
and crops.tsv: gid offsets kind tiles class cells screen frame box bgmaps shotmatch evidence png
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(TOOLS, "shared", "tools"))
sys.path.insert(0, TOOLS)
from screen_attribute import chunk_index, obj_cells   # noqa: E402

MAP_BASE, MAP_SIZE, MAP_CELLS = 0x18000, 0x800, 1024   # 16 BG maps of 32x32 u16 entries


def map_refs(vram):
    """{tile index: [(map, col, row, palette bank)]} over every non-empty screen map."""
    refs = {}
    for m in range((len(vram) - MAP_BASE) // MAP_SIZE):
        base = MAP_BASE + m * MAP_SIZE
        if vram[base:base + MAP_SIZE] == bytes(MAP_SIZE):
            continue
        for e in range(MAP_CELLS):
            ent = int.from_bytes(vram[base + e * 2:base + e * 2 + 2], "little")
            if ent & 0x3FF:
                refs.setdefault(ent & 0x3FF, []).append(
                    (m, e % 32, e // 32, (ent >> 12) & 7))
    return refs


def tile_rgb(block, pal):
    """32 planar 4bpp bytes -> 8x8 RGB with the palette bank `pal` (16 colours per bank)."""
    px = np.zeros((8, 8), np.uint8)
    for y in range(8):
        lo, hi = block[y], block[y + 8]
        for x in range(8):
            px[y][x] = ((lo >> x) & 1) | (((hi >> x) & 1) << 1)
    return np.stack([pal[px & 15, 0], pal[px & 15, 1], pal[px & 15, 2]], -1)


def shot_blocks(shot):
    """{8x8 pixel block -> (x, y)} for the SHOT, first hit kept."""
    q = shot >> 3
    out = {}
    for y in range(shot.shape[0] - 7):
        for x in range(shot.shape[1] - 7):
            out.setdefault(q[y:y + 8, x:x + 8].tobytes(), (x, y))
    return out


def composite(cells, z):
    """{(x, y): 8x8 RGB} -> (image, bbox) at zoom z; magenta marks a cell absent here."""
    xs = [c[0] for c in cells]
    ys = [c[1] for c in cells]
    x0, x1, y0, y1 = min(xs), max(xs) + 8, min(ys), max(ys) + 8
    w, h = x1 - x0, y1 - y0
    canvas = np.zeros((h, w, 3), np.uint8)
    canvas[:, :, 0] = 200
    canvas[:, :, 2] = 200
    for (x, y), rgb in cells.items():
        for dy in range(8):
            if not 0 <= y + dy - y0 < h:
                continue
            for dx in range(8):
                if not 0 <= x + dx - x0 < w:
                    continue
                canvas[y + dy - y0, x + dx - x0] = rgb[dy][dx]
    return Image.fromarray(canvas).resize((w * z, h * z), Image.NEAREST), (x0, y0, x1, y1)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--probes", default=os.path.join(TOOLS, "probes"))
    ap.add_argument("--records", default=os.path.join(TOOLS, "..", "work", "hgscan2"))
    ap.add_argument("--groups", default=os.path.join(TOOLS, "..", "work", "hgscan2", "groups.tsv"))
    ap.add_argument("--out", default=os.path.join(TOOLS, "probes", "_crops"))
    ap.add_argument("--zoom", type=int, default=2)
    ap.add_argument("--sheet-w", type=int, default=1400, help="montage sheet width px")
    ap.add_argument("--kinds", default="hg04,hg05,lz4,lz8")
    ap.add_argument("--bpp", type=int, default=4)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    rom = open(a.rom, "rb").read()
    idx, nrows = chunk_index(rom, a.records, a.kinds.split(","), a.bpp)
    groups = [ln.split("\t") for ln in
              open(a.groups, encoding="utf-8").read().splitlines()[1:]]
    gid_of = {int(o, 16): p[0] for p in groups for o in p[10].split(",")}

    seen, frames = {}, 0
    for screen in sorted(os.listdir(a.probes)):
        d = os.path.join(a.probes, screen)
        if not os.path.isdir(d):
            continue
        for name in sorted(os.listdir(d)):
            if not name.endswith("_vramfull.bin"):
                continue
            fr = int(name.split("_")[0][1:])
            tag = os.path.join(d, "f%06d" % fr)
            vram = open(tag + "_vramfull.bin", "rb").read()
            raw = np.frombuffer(open(tag + "_palette.bin", "rb").read(), np.uint16).reshape(-1, 1)
            pal = np.concatenate([(raw & 0x1F) << 3 | (raw & 0x1F) >> 2,
                                  ((raw >> 5) & 0x1F) << 3 | ((raw >> 5) & 0x1F) >> 2,
                                  ((raw >> 10) & 0x1F) << 3 | ((raw >> 10) & 0x1F) >> 2],
                                 1).astype(np.uint8)
            cells_of = obj_cells(open(tag + "_oam.bin", "rb").read()) \
                if os.path.exists(tag + "_oam.bin") else {}
            refs = map_refs(vram)
            shot_p = os.path.join(d, "f%06d.png" % fr)
            shot = np.asarray(Image.open(shot_p).convert("RGB")) if os.path.exists(shot_p) else None
            blocks = shot_blocks(shot) if shot is not None else {}
            frames += 1
            for o in range(0, len(vram) - 31, 32):
                b = vram[o:o + 32]
                if b == bytes(32):
                    continue
                recs = {r for r, _ in idx.get(b, ())}
                if not recs:
                    continue
                objs = cells_of.get(o, ())
                seen_at = blocks.get((tile_rgb(b, pal[:16]) >> 3).tobytes())
                if seen_at is None:                # try every palette bank
                    for bank in range(1, 16):
                        seen_at = blocks.get((tile_rgb(b, pal[bank * 16:bank * 16 + 16])
                                              >> 3).tobytes())
                        if seen_at:
                            break
                for rec in recs:
                    g = gid_of.get(rec)
                    if not g:
                        continue
                    ent = seen.setdefault((g, screen, fr), {"obj": {}, "px": {}, "pxref": {},
                                                            "objmiss": 0})
                    placed = False
                    for cx, cy, *_rest in objs:
                        if shot is None:
                            continue
                        y0, x0 = max(cy, 0), max(cx, 0)
                        tile = shot[y0:min(y0 + 8, shot.shape[0]),
                                    x0:min(x0 + 8, shot.shape[1])]
                        if tile.size:
                            pad = np.zeros((8, 8, 3), np.uint8)
                            pad[:tile.shape[0], :tile.shape[1]] = tile
                            ent["obj"][(cx, cy)] = pad
                            placed = True
                    if not placed:
                        ent["objmiss"] += 1
                    if seen_at and shot is not None:
                        ent["px"][o] = shot[seen_at[1]:seen_at[1] + 8, seen_at[0]:seen_at[0] + 8]
                        ent["pxref"][o] = refs.get(o // 32, ())
    print("%d frames scanned, %d %dbpp records indexed" % (frames, nrows, a.bpp))

    # one crop per group: the frame that displays the most of it
    font = ImageFont.load_default(size=11)
    best = {}
    for (g, screen, fr), ent in seen.items():
        n = len(ent["obj"]) + len(ent["px"])
        if n > best.get(g, (-1,))[0]:
            best[g] = (n, screen, fr, ent)
    rows, tiles_png = [], []
    for p in groups:
        g = p[0]
        n, screen, fr, ent = best.get(g, (-1, "", "", None))
        cells, layer, match, evid, bgmaps = {}, "", "", "", ""
        if ent is not None:
            maps = sorted({m for o in ent["pxref"] for m, _c, _r, _b in ent["pxref"][o]})
            bgmaps = ",".join(str(m) for m in maps)
            if ent["obj"]:
                cells, layer, match = ent["obj"], "obj", "shot"
                evid = "OAM cells draw its tiles at %s f%s (%d cells)" % (screen, fr, len(cells))
            elif ent["px"]:
                cells = {(i * 8, 0): rgb for i, rgb in enumerate(ent["px"].values())}
                match = "%d/%d" % (len(ent["px"]), len(ent["px"]) + ent["objmiss"])
                evid = "%d of its tile blocks appear verbatim in the %s f%s shot (cells packed " \
                       "left to right); BG map cells %s" % (len(ent["px"]), screen, fr, bgmaps or "-")
            else:
                evid = ("its bytes sit in VRAM at %s f%s but no OAM cell reads them (%d blocks) "
                        "and no displayed pixel matches them in the shot%s"
                        % (screen, fr, ent["objmiss"],
                           "; BG map cells %s reference the tile indices" % bgmaps if bgmaps else ""))
        png = ""
        if cells:
            im, box = composite(cells, a.zoom)
            if (box[2] - box[0]) * (box[3] - box[1]) <= 48 * 48:   # a 1-tile fragment is
                im, box = composite(cells, a.zoom + 2)             # unreadable at 2x
            lab = "g%s %s %st %s f%d %dcells %s:%d,%d,%d,%d seen%s" % (
                g, p[10].split(",")[0], p[3], screen, fr, len(cells), layer, *box, match)
            out = Image.new("RGB", (im.width, im.height + 13), 12)
            out.paste(im, (0, 13))
            ImageDraw.Draw(out).text((0, 1), lab, fill=(255, 255, 0), font=font)
            png = "g%s_%s_%s_f%d.png" % (g, p[10].split(",")[0], screen, fr)
            out.save(os.path.join(a.out, png))
            tiles_png.append((g, png))
        rows.append((g, p[10], p[1], p[3], p[11], len(cells), screen, fr,
                     "%s:%d,%d,%d,%d" % (layer, *box) if cells else "", bgmaps, match, evid, png))
    with open(os.path.join(a.out, "crops.tsv"), "w", encoding="utf-8") as fh:
        fh.write("gid\toffset\tkind\ttiles\tclass\tcells\tscreen\tframe\tbox\tbgmaps"
                 "\tshotmatch\tevidence\tpng\n")
        for r in rows:
            fh.write("\t".join(str(x) for x in r) + "\n")

    # montage sheets for the eye pass: shelf-packed and size-bounded, so the viewer never
    # scales a wall of crops down until an 8 px glyph disappears
    W, H = a.sheet_w, 1300
    st = {"sheet": None, "x": 0, "y": 0, "rh": 0, "batch": [], "num": 0}

    def flush():
        if st["sheet"] is not None:
            path = os.path.join(a.out, "sheet_%02d.png" % st["num"])
            st["sheet"].save(path)
            print("sheet %-12s %s" % (os.path.basename(path), " ".join(st["batch"])))
        st.update(sheet=None, x=0, y=0, rh=0, batch=[], num=st["num"] + 1)

    for g, name in tiles_png:
        im = Image.open(os.path.join(a.out, name))
        if st["sheet"] is None:
            st["sheet"] = Image.new("RGB", (W, H), 30)
        if st["x"] + im.width > W:
            st["x"], st["y"], st["rh"] = 0, st["y"] + st["rh"] + 6, 0
        if st["y"] + im.height > H:
            flush()
            st["sheet"] = Image.new("RGB", (W, H), 30)
        st["sheet"].paste(im, (st["x"] + 3, st["y"] + 3))
        st["x"] += im.width + 6
        st["rh"] = max(st["rh"], im.height)
        st["batch"].append(g)
    flush()
    print("%d groups -> %d crops, %d with nothing displayed (%s)"
          % (len(groups), len(tiles_png), len(groups) - len(tiles_png),
             os.path.join(a.out, "crops.tsv")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
