#!/usr/bin/env python3
"""gfx_labelbands.py - typeset one English label over a tile-atlased ROM region.

Menu chrome labels are made of 8x8 tiles scattered through an atlas blob (one
ROM block per visible tile cell, blank cells dropped), so no single rectangular
block can be typeset. The word is rendered once into the label's screen box and
each tile is cut from the box at its own cell, then written back over its own
32-byte ROM block (equal length) and recorded in the drawn-label TSV.

Tile cells come from tools/atlasmap.py (binary zeroing sweep), so
--tiles-from takes that tool's TSV plus the label rectangle.

  gfx_labelbands.py ROM --box X:Y:W:H --text WORD [--scale S] [--fg I] [--outline I]
                      [--tile OFF:X:Y ...] [--tiles-from MAP.TSV --only X:Y:W:H]
                      --tsv patches/gfx_labels.tsv --png PREVIEW.png [--apply]
"""
import argparse
import sys

sys.path.insert(0, "tools")
from PIL import Image, ImageDraw, ImageFont

from gbagfx import decode, encode, read_pal
from gfx_labels import blit, text_w


def tiles_from_tsv(path, only):
    """atlasmap rows -> [(rom_off, x, y)] tile origins for tiles touching the box.

    The zeroing sweep records each block's *visible* pixels, so a block's origin is
    only pinned to within [x1-7, x0]; snap it to the tile grid the full-size bboxes
    reveal, else bottom-right-align."""
    rows = [(int(f[1], 16), int(f[2]), int(f[3]), int(f[4]), int(f[5]))
            for f in (r.split("\t") for r in open(path)) if len(f) == 6 and f[1] != "-"]
    ax = [x0 for _, x0, _, x1, _ in rows if x1 - x0 == 7]
    ay = [y0 for _, _, y0, _, y1 in rows if y1 - y0 == 7]
    ox, oy, ow, oh = only

    def snap(lo, hi, anchors):
        if hi - lo == 7:
            return lo
        cand = [a for a in anchors if lo >= a and hi < a + 8]
        return min(cand, key=lambda a: abs(a - (hi - 7))) if cand else hi - 7

    out = []
    for off, x0, y0, x1, y1 in rows:
        tx, ty = snap(x0, x1, ax), snap(y0, y1, ay)
        if tx < ox + ow and tx + 8 > ox and ty < oy + oh and ty + 8 > oy:
            out.append((off, tx, ty))
    return out




def line_mask(line, font, tracking):
    """one TTF line -> 1-px bitmap with per-character tracking"""
    asc, desc = font.getmetrics()
    # canvas must fit advances + tracking, not just the font's own advance total
    w = 1 + sum(int(font.getlength(ch)) + tracking for ch in line) + 4
    m = Image.new("L", (w, asc + desc), 0)
    d = ImageDraw.Draw(m)
    x = 1
    for ch in line:
        d.text((x, 1), ch, fill=255, font=font)
        x += int(font.getlength(ch)) + tracking
    return m.crop(m.getbbox())


def stamp(mask, bw, bh, x, y, im):
    px = im.load()
    for j in range(im.height):
        for i in range(im.width):
            if px[i, j] > 110 and 0 <= x + i < bw and 0 <= y + j < bh:
                mask[(y + j) * bw + x + i] = 1


def tile_list(specs, box):
    """Parse `--tile OFF:X:Y` specs, REJECTING origins whose 8x8 cannot reach the box.

    The crop looks each tile pixel up on the canvas at (x+col, y+row); an origin
    outside the box puts every lookup outside, so the pass keeps every source byte
    and still reports "patched N tiles" - `OFF:0:0` clear passes silently rewrote
    nothing for a whole pass (game-1 pass 72)."""
    bx, by, bw, bh = box
    out = []
    for t in specs:
        f = t.split(":")
        if len(f) != 3:
            raise SystemExit("--tile %r: expected OFF:X:Y" % t)
        off, x, y = (int(v, 0) for v in f)
        if x >= bx + bw or y >= by + bh or x + 8 <= bx or y + 8 <= by:
            raise SystemExit("--tile %s: origin %d,%d paints nothing inside box "
                             "%d,%d %dx%d - give it the tile's true screen origin"
                             % (t, x, y, bx, by, bw, bh))
        out.append((off, x, y))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--box", required=True, help="X:Y:W:H absolute screen box")
    ap.add_argument("--fmt", default="gba", choices=("chunky", "gba", "gba8"),
                    help="tile encoding in the ROM (chunky = 4bpp planar)")
    ap.add_argument("--text", required=True, help="lines separated by |")
    ap.add_argument("--tile", action="append", default=[], help="OFF:X:Y one tile")
    ap.add_argument("--tiles-from", help="atlasmap TSV")
    ap.add_argument("--tiles-map", help="atlasgrid TSV (OFF OLD X Y): exact BG tile cells")
    ap.add_argument("--only", help="X:Y:W:H select cells from --tiles-from")
    ap.add_argument("--scale", type=int, default=1)
    ap.add_argument("--font", help="TTF to typeset with (default: the built-in 5x7 ROM font)")
    ap.add_argument("--size", type=int, default=16, help="--font pixel size")
    ap.add_argument("--tracking", type=int, default=1, help="--font extra px between glyphs")
    ap.add_argument("--fg", type=lambda x: int(x, 0), default=1)
    ap.add_argument("--outline", type=lambda x: int(x, 0),
                    help="dilate the glyphs one pixel in this index (JP ink is outlined)")
    ap.add_argument("--bg", type=lambda x: int(x, 0), default=0)
    ap.add_argument("--ink", help="comma list of tile indices holding Japanese artwork: "
                                  "those pixels are replaced with --bg")
    ap.add_argument("--shot", help="screenshot of the unpatched screen: pixels that are not "
                                   "JP glyph ink there keep their original tile pixel")
    ap.add_argument("--pal", help="pal.bin for the preview")
    ap.add_argument("--bar", help="Y0:Y1 underline-bar rows: rebuild the bar from the "
                                  "shot's colours instead of clearing kanji strokes over it")
    ap.add_argument("--palidx", type=int, default=16)
    ap.add_argument("--tsv")
    ap.add_argument("--png", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()

    bx, by, bw, bh = [int(v, 0) for v in a.box.split(":")]
    ink_idx = {int(v, 0) for v in a.ink.split(",")} if a.ink else set()
    tiles = tile_list(a.tile, (bx, by, bw, bh))
    if a.tiles_from:
        assert a.only, "--tiles-from needs --only"
        tiles += tiles_from_tsv(a.tiles_from, [int(v, 0) for v in a.only.split(":")])
    if a.tiles_map:
        ox, oy, ow, oh = [int(v, 0) for v in (a.only or a.box).split(":")]
        tiles += [(int(f[0], 0), int(f[1]), int(f[2]))
                  for f in (r.split("\t") for r in open(a.tiles_map))
                  if len(f) == 3 and ox <= int(f[1]) < ox + ow and oy <= int(f[2]) < oy + oh]
    assert tiles, "no tiles"
    shot = Image.open(a.shot).convert("RGB").load() if a.shot else None
    pal = read_pal(a.pal) if a.pal else None
    bar = {}

    mask = [0] * (bw * bh)
    lines = a.text.split("|")
    paint = {(x0 + dx - bx, y0 + dy - by) for _, x0, y0 in tiles
             for dy in range(8) for dx in range(8)
             if 0 <= x0 + dx - bx < bw and 0 <= y0 + dy - by < bh}
    if a.font:
        font = ImageFont.truetype(a.font, a.size)
        ims = [line_mask(l, font, a.tracking) for l in lines]
        widest = max(im.width for im in ims)
        if widest > bw:
            raise SystemExit("text %r is %d px wide, box is %d" % (lines[0], widest, bw))
        lh = max(im.height for im in ims) + 1
        best = None
        for ddy in range(-8, 9):
            for ddx in range(-8, 9):
                bad = 0
                for k, im in enumerate(ims):
                    px = (bw - im.width) // 2 + ddx
                    py = (bh - len(lines) * lh) // 2 + k * lh + ddy
                    p = im.load()
                    for j in range(im.height):
                        for i in range(im.width):
                            if p[i, j] > 110:
                                bad += sum((px + i + ox, py + j + oy) not in paint
                                           for oy in (-1, 0, 1) for ox in (-1, 0, 1))
                if best is None or bad < best[0]:
                    best = (bad, ddx, ddy)
        if best[0]:
            print("WARNING: %d ink px fall where no tile draws (shift %d,%d)" % best,
                  file=sys.stderr)
        y = (bh - len(lines) * lh) // 2 + best[2]
        for im in ims:
            stamp(mask, bw, bh, (bw - im.width) // 2 + best[1], y, im)
            y += lh
    else:
        lh = 8 * a.scale
        y = (bh - len(lines) * lh) // 2 + (a.scale - 1)
        for lnn in lines:
            tw = text_w(lnn, a.scale)
            if tw > bw:
                raise SystemExit("text %r is %d px wide, box is %d" % (lnn, tw, bw))
            blit(mask, bw, bh, (bw - tw) // 2, y, lnn, a.scale, 1)
            y += lh

    img = [a.bg] * (bw * bh)
    if a.outline is not None:
        for j in range(bh):
            for i in range(bw):
                near = any(mask[min(bh - 1, max(0, j + dy)) * bw + min(bw - 1, max(0, i + dx))]
                           for dy in (-1, 0, 1) for dx in (-1, 0, 1))
                if near:
                    img[j * bw + i] = a.outline
    for i, m in enumerate(mask):
        if m:
            img[i] = a.fg
    rom = bytearray(open(a.rom, "rb").read())
    rows = []
    seen = set()
    if a.bar:
        assert shot, "--bar needs --shot"
        span, cnt = {}, {}
        by0, by1 = [int(v) for v in a.bar.split(":")]
        for sy in range(by0, by1 + 1):
            row = [shot[bx + i, sy] for i in range(bw)]
            col = [i for i, p in enumerate(row) if max(p) - min(p) >= 0x25]
            if col:
                span[sy] = (col[0], col[-1] + 1)
                cnt[sy] = {}
        for off, x, y in tiles:
            src = decode(a.fmt, bytes(rom[off:off + 32]))
            for r in range(8):
                sy = y + r
                if sy in span:
                    for c in range(8):
                        if span[sy][0] <= x + c - bx < span[sy][1]:
                            v = src[r * 8 + c]
                            cnt[sy][v] = cnt[sy].get(v, 0) + 1
        bar = {sy: (*span[sy], max(d, key=d.get)) for sy, d in cnt.items() if d}
    for off, x, y in tiles:
        if off in seen:
            continue
        seen.add(off)
        old = bytes(rom[off:off + 32])
        src = decode(a.fmt, old)
        crop = []
        for r in range(8):
            for c in range(8):
                sx, sy = x + c, y + r
                if not (bx <= sx < bx + bw and by <= sy < by + bh):
                    crop.append(src[r * 8 + c])
                elif img[(sy - by) * bw + sx - bx] != a.bg:
                    crop.append(img[(sy - by) * bw + sx - bx])
                elif sy in bar and bar[sy][0] <= sx - bx < bar[sy][1]:
                    crop.append(bar[sy][2])
                elif src[r * 8 + c] in ink_idx:
                    crop.append(a.bg)
                elif shot:
                    p = shot[sx, sy]
                    ink = max(p) - min(p) < 0x25 and not 0x45 <= max(p) <= 0x80
                    crop.append(a.bg if ink else src[r * 8 + c])
                elif ink_idx:
                    crop.append(src[r * 8 + c])
                else:
                    crop.append(a.bg)
        new = encode(a.fmt, crop)
        rows.append((off, old, new, x, y))
        if a.apply:
            rom[off:off + 32] = new
    if a.apply:
        open(a.rom, "wb").write(rom)
        print("patched %s (%d tiles)" % (a.rom, len(rows)))
    if a.tsv:
        with open(a.tsv, "a", encoding="utf-8") as f:
            for off, old, new, *_ in rows:
                f.write("%d\t%s\t%s\n" % (off, old.hex(), new.hex()))
        print("appended %d rows to %s" % (len(rows), a.tsv))

    scale = 4
    out = Image.new("RGB", ((bw * 2 + 4) * scale, bh * scale))
    for off, old, new, x, y in rows:
        t = decode(a.fmt, old)
        for r in range(8):
            for c in range(8):
                px, py = c + x - bx, y - by + r
                if not 0 <= px < bw or not 0 <= py < bh:
                    continue
                pairs = ((px, t[r * 8 + c]), (bw + 4 + px, img[py * bw + px]))
                for dst, src in pairs:
                    rgb = (pal[a.palidx + src] if pal and a.palidx + src < len(pal)
                           else (src * 17, src * 17, src * 17))
                    for sy in range(scale):
                        for sx in range(scale):
                            out.putpixel((dst * scale + sx, py * scale + sy), rgb)
    out.save(a.png)
    print("preview", a.png, "(old | new)")


if __name__ == "__main__":
    main()
