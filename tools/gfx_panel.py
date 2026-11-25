#!/usr/bin/python3 -X utf8
"""gfx_panel.py - letter the free-play in-match side panel (patches/gfx_panel.tsv).

The right-hand column of the free-play board screen (x176-240, y0-160) is not tiles and
not a font: it is a **linear 8bpp canvas pool**, one byte per screen pixel, colour index
0x38-0x5f (0x3f = white label ink; 0x40-0x5f the plate's grey-lavender ramp, 0x40 dark
-> 0x5f light; 0x38-0x3b the avatar/edge art). Pass 58 decoded the storage order cold
(`tools/patchdiff.py --mask` on 0x20 fills at known offsets, `work/gfx/p58/probe/`):

    offset = 0x3AAE00 + 0x200*m + 0x20*k + 4*r + s   (m = band, k = 0..15, r = 0..7, s = 0..3)
    band y = 72 + 8*m
    k even: G = k + (r % 2 == 0)             V = 3 + (r + 1) // 2
    k odd : G = k + (0 if r == 0 else 1 + (r % 2 == 0))   V = 7 if r == 0 else (r - 1) // 2
    x = 176 + 4 * (G % 16) + s               y = band y + V + 8 * (G // 16)

So each 0x20 entry paints one 4 px x 8 px strip, stored as eight 4-px groups whose x steps
by +4 every second group (a staircase); k steps x by +4, m steps y by +8. Proven two ways:
the mask of every 0x20 fill window in 0x3AB000-0x3AC400 matches this map, and the decoded
canvas reproduces the f14000 screenshot pixel-for-pixel - 280 of 5604 px differ, all of
them under the OBJ name/value cells (tools/mgba_snap.py OAM dump).

The two kana label rows of each player box sit at x185-215, 7 rows tall (y79-85 アゲハマ /
y95-101 モクスウ in the top box, y124-130 / y140-146 in the bottom). Zeroing the pool drops
plate and ink together, so the paint clears the ink to the plate ramp (per-column median of
the surrounding plate values) and redraws English in the kana's own index 0x3f:

  モクスウ -> MOVES   5x7 capitals, pitch 6 (the house family, ruling 26), 29 px
  アゲハマ -> PRISONERS 4x6 capitals (FONT4), pitch 5, 44 px - the full word fits the
             plate, which runs to x234 (the value cells' OBJ art is at y87-102 / y132-139,
             clear of both label rows), so nothing is abbreviated.

    python3 -X utf8 tools/gfx_panel.py pre_gfx.gba --tsv patches/gfx_panel.tsv [--png PNG]
    python3 -X utf8 tools/gfx_panel.py "rom/Hikaru no Go (Japan).gba" --dump PNG
    python3 -X utf8 tools/gfx_panel.py work/gfx/p58/scratch.gba --scratch
    python3 -X utf8 tools/gfx_panel.py --selftest
ROM must be the post-text, pre-gfx image, so `old` matches build.py's drift assert:
    python3 -X utf8 tools/shared/tools/bps.py apply "rom/Hikaru no Go (Japan).gba" \\
        patches/hikago_v0.3_text.bps work/gfx/p58/pre_gfx.gba
    python3 -X utf8 tools/text2.py insert work/gfx/p58/pre_gfx.gba text/untranslated.tsv work/gfx/p58/pre_gfx.gba
    python3 -X utf8 tools/text2.py insert work/gfx/p58/pre_gfx.gba text/script.tsv work/gfx/p58/pre_gfx.gba
"""
import argparse
import os
import sys
from statistics import median

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "shared", "tools"))
from gfx_font import FONT4, GLYPHS        # noqa: E402

X0, Y0 = 176, 72                  # canvas anchor: offset 0x3AAE00 == screen (176,72)
POOL = (0x3AAE00, 0x3AC400)       # the windows this stage may touch
INK = 0x3F                        # white label ink == the kana's own colour index
W, H = 64, 96                     # panel column x176-240, y72-168
LABELS = (                        # word, font, cap pitch, search box (x0, y0, x1, y1)
    ("PRISONERS", FONT4, 5, (180, 76, 220, 88)),    # アゲハマ (prisoners), top box
    ("MOVES", GLYPHS, 6, (180, 92, 220, 104)),      # モクスウ (moves), top box
    ("PRISONERS", FONT4, 5, (180, 121, 220, 133)),  # アゲハマ, bottom box
    ("MOVES", GLYPHS, 6, (180, 137, 220, 149)),     # モクスウ, bottom box
)


def cell(off):
    """Pool byte offset -> screen pixel."""
    m, rest = divmod(off - POOL[0], 0x200)
    k, q = divmod(rest, 0x20)
    r, s = divmod(q, 4)
    if k % 2 == 0:
        g, v = k + (1 if r % 2 == 0 else 0), 3 + (r + 1) // 2
    else:
        g, v = k + (0 if r == 0 else 1 + (1 if r % 2 == 0 else 0)), (7 if r == 0 else (r - 1) // 2)
    return X0 + 4 * (g % 16) + s, Y0 + 8 * m + v


def rcell(x, y):
    """Screen pixel -> pool byte offset (the inverse of `cell`)."""
    return _INV[(x - X0, y - Y0)]


_INV = {}
for _m in range((POOL[1] - POOL[0]) // 0x200):
    for _k in range(16):
        for _r in range(8):
            for _s in range(4):
                _o = POOL[0] + 0x200 * _m + 0x20 * _k + 4 * _r + _s
                _x, _y = cell(_o)
                _INV[(_x - X0, _y - Y0)] = _o


def selftest():
    """The packing is a bijection: every pool byte feeds one pixel and `rcell` inverts `cell`."""
    for off in range(POOL[0], POOL[1]):
        assert rcell(*cell(off)) == off, hex(off)
    xs = [x for x, _ in _INV]
    ys = [y for _, y in _INV]
    print("%d bytes -> %d distinct px, x%d-%d y%d-%d" % (
        POOL[1] - POOL[0], len(_INV), X0 + min(xs), X0 + max(xs), Y0 + min(ys), Y0 + max(ys)))


def canvas(rom):
    """Flat W x H row-major pixel list of the panel column, from the pool."""
    img = [0] * (W * H)
    for off in range(POOL[0], POOL[1]):
        x, y = cell(off)
        img[(y - Y0) * W + (x - X0)] = rom[off]
    return img


def paint(img):
    """Clear the kana ink and draw the English labels; return the pixels touched."""
    touched = []
    for word, font, pitch, (bx0, by0, bx1, by1) in LABELS:
        box = [(x, y) for y in range(by0, by1 + 1)
               for x in range(bx0, bx1 + 1) if img[(y - Y0) * W + (x - X0)] == INK]
        xs = [p[0] for p in box]
        ys = [p[1] for p in box]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        assert x1 - x0 >= 20 and y1 - y0 >= 5, (word, x0, y0, x1, y1)
        for x in range(x0, x1 + 1):                    # ink -> plate ramp
            col = [img[(y - Y0) * W + (x - X0)] for y in range(y0 - 2, y1 + 3)
                   if img[(y - Y0) * W + (x - X0)] != INK]
            fill = int(median(col))
            for y in range(y0, y1 + 1):
                p = (y - Y0) * W + (x - X0)
                if img[p] == INK:
                    img[p] = fill
        gw = len(font[word[0]][0])
        width = (len(word) - 1) * pitch + gw
        assert x0 + width - 1 <= 234, (word, width)   # the plate ends at x234
        y = y1 - (len(font[word[0]]) - 1)             # baseline on the kana's last row
        for i, ch in enumerate(word):
            for gy, row in enumerate(font[ch]):
                for gx, c in enumerate(row):
                    if c == "#":
                        img[(y + gy - Y0) * W + x0 - X0 + i * pitch + gx] = INK
        touched += [(x, y) for y in range(y0, y1 + 1)
                    for x in range(x0, max(x1, x0 + width - 1) + 1)]
    return touched


def newbytes(img, off, n):
    """The painted bytes at a run of pool offsets."""
    return bytes(img[(cell(off + i)[1] - Y0) * W + cell(off + i)[0] - X0] for i in range(n))


def runs(img, rom, touched):
    """Changed pixels -> contiguous (offset, length) runs."""
    offs = [rcell(x, y) for x, y in touched
            if rom[rcell(x, y)] != img[(y - Y0) * W + (x - X0)]]
    out = []
    for o in sorted(set(offs)):
        if out and out[-1][0] + out[-1][1] == o:
            out[-1][1] += 1
        else:
            out.append([o, 1])
    return [(o, n) for o, n in out]


def render(img, path, scale=4):
    from PIL import Image
    im = Image.new("L", (W, H))
    im.putdata([0 if v == INK else min(255, max(0, (v - 0x3F) * 6)) for v in img])
    im.resize((W * scale, H * scale), Image.NEAREST).save(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("rom", nargs="?")
    ap.add_argument("--tsv")
    ap.add_argument("--dump", metavar="PNG", help="render the ROM's current canvas")
    ap.add_argument("--png", metavar="PNG", help="render the painted canvas")
    ap.add_argument("--scratch", action="store_true", help="paint the ROM in place (pass a copy)")
    ap.add_argument("--selftest", action="store_true", help="assert the packing is a bijection")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    rom = bytearray(open(a.rom, "rb").read())
    if a.dump:
        render(canvas(rom), a.dump)
        print("dumped", a.dump)
        return
    img = canvas(rom)
    rs = runs(img, rom, paint(img))
    for off, n in rs:
        assert POOL[0] <= off and off + n <= POOL[1], hex(off)
    print("changed %d bytes in %d runs, spans %s" % (
        sum(n for _, n in rs), len(rs), " ".join("%06X+%X" % (o, n) for o, n in rs)))
    if a.png:
        render(img, a.png)
        print("painted", a.png)
    if a.tsv:
        rows = ["%d\t%s\t%s" % (off, rom[off:off + n].hex(), newbytes(img, off, n).hex())
                for off, n in rs]
        assert all(len(r.split("\t")) == 3 for r in rows), "column count"
        head = ("# rom_offset\told_hex\tnew_hex - free-play side panel labels, 8bpp canvas "
                "pool (tools/gfx_panel.py)")
        open(a.tsv, "w").write("\n".join([head] + rows) + "\n")
        print("wrote", a.tsv)
    if a.scratch:
        for off, n in rs:
            rom[off:off + n] = newbytes(img, off, n)
        open(a.rom, "wb").write(rom)
        print("applied to", a.rom)


if __name__ == "__main__":
    main()
