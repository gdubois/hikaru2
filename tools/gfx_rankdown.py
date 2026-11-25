#!/usr/bin/env python3
"""gfx_rankdown.py - letter the rank-DOWN bubble in English (patches/gfx_rankdown.tsv).

The rank-DOWN bubble is the sibling of the rank-up banner: scene object record
`0x321E14` names art `0x500704`-`0x501324` (docs/re/graphics.md §Rank-up banner, pass 55),
and it is the **same canvas in the same codec** - chunky 4bpp, row-major 8x8, low nibble =
left pixel (the engine copies these blocks verbatim). The record's art pointer addresses an
`HG` container header (magic `48 47`) at `0x500704+0x20`, byte-identical to the up-block's at
`0x4FFAE4`, and the 96 canvas tiles follow it: `0x500724` = 32x64 right cap,
`0x500B24` = 64x64 left part. The header is not canvas and is left untouched, as there.

Read side by side they hold ONE speech bubble: 「ランクが下がりました」 "your rank went down",
two kana lines (canvas rows 12-38 - five rows lower than the up-bubble's 7-32, because the
tail hangs on the other side) and the tail. Index map is the up-bubble's: bubble body 15,
outline+tail gradient 5-14, kana stroke 1-4 with an 8-14 antialias halo, 0 transparent.

Paint = kana ink only, index-preserving. The outline+tail is the single non-transparent,
non-body component that reaches the canvas edge; the other 12 components (all inside rows
12-38) are kana strokes and fragments, cleared to the body index. The English is drawn with
the repo's 5x7 capitals at pitch 6 in index 1 - the kana's own stroke index (ruling 26, pass
51 family), same as tools/gfx_rankup.py. Re-colouring stays off the table: pass 56's shot
shows index 1 renders near-black on the cream body, which is what the ink wants anyway.

    python3 -X utf8 tools/gfx_rankdown.py ROM --tsv patches/gfx_rankdown.tsv [--png PNG]
    python3 -X utf8 tools/gfx_rankdown.py "build/Hikaru no Go (English).gba" --dump PNG
ROM must be the post-text, pre-gfx image, so `old` matches build.py's drift assert:
    python3 -X utf8 tools/shared/tools/bps.py apply "rom/Hikaru no Go (Japan).gba" \\
        patches/hikago_v0.3_text.bps work/qa/pre_gfx.gba
    python3 -X utf8 tools/text2.py insert work/qa/pre_gfx.gba text/untranslated.tsv work/qa/pre_gfx.gba
    python3 -X utf8 tools/text2.py insert work/qa/pre_gfx.gba text/script.tsv work/qa/pre_gfx.gba
"""
import argparse
import os
import sys
from collections import deque

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gfx_labels import block_get, block_put, blit, text_w  # noqa: E402

LEFT, RIGHT = 0x500B24, 0x500724      # 64x64 left part, 32x64 right cap
OBJS = ((LEFT, 64), (RIGHT, 32))
W, H = 96, 64                         # the two objects as one canvas
BODY, INK = 15, 1                     # bubble body / kana stroke index
LINES = ("YOUR RANK", "WENT DOWN")    # 「ランクが下がりました」, mirrors "WENT UP"


def strip_get(rom):
    """The two objects side by side, row by row (never buffer-to-buffer)."""
    a = block_get(rom, LEFT, 64, H, "chunky")
    b = block_get(rom, RIGHT, 32, H, "chunky")
    return [v for y in range(H)
            for v in a[y * 64:(y + 1) * 64] + b[y * 32:(y + 1) * 32]]


def part_of(img, w, x0):
    return [v for y in range(H) for v in img[y * W + x0:y * W + x0 + w]]


def kana(img):
    """Kana ink pixels: every 8-connected component of non-transparent, non-body
    pixels except the outline+tail (the one reaching the canvas edge)."""
    lab = [-1] * (W * H)
    comps = []
    for p, v in enumerate(img):
        if v in (0, BODY) or lab[p] >= 0:
            continue
        lab[p] = len(comps)
        comps.append([p])
        q = deque([p])
        while q:
            c = q.popleft()
            x, y = c % W, c // W
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    nx, ny = x + dx, y + dy
                    n = ny * W + nx
                    if (0 <= nx < W and 0 <= ny < H and img[n] not in (0, BODY)
                            and lab[n] < 0):
                        lab[n] = lab[c]
                        comps[lab[c]].append(n)
                        q.append(n)
    ink = [c for c in comps
           if not any(p % W in (0, W - 1) or p // W in (0, H - 1) for p in c)]
    assert len(ink) == 12, "expected 12 kana components, got %d" % len(ink)
    return [p for c in ink for p in c]


def paint(img):
    """Clear the kana, letter the English, return (cleared, inked) pixel lists."""
    kp = kana(img)
    ys = sorted({p // W for p in kp})
    bands = []                             # the JP line bands: 12-23 and 26-38
    for v in ys:
        if bands and v == bands[-1][1] + 1:
            bands[-1][1] = v
        else:
            bands.append([v, v])
    cx = (min(p % W for p in kp) + max(p % W for p in kp)) // 2   # JP centre line = 45
    for p in kp:
        img[p] = BODY
    inked = []
    assert len(bands) == len(LINES), "kana sits in %d bands, %d lines to letter" % (
        len(bands), len(LINES))
    for (y0, y1), line in zip(bands, LINES):
        x = cx - text_w(line) // 2
        y = y0 + (y1 - y0 + 1 - 7) // 2
        snap = img[:]
        blit(img, W, H, x, y, line, 1, INK)
        for p, v in enumerate(img):
            if v != snap[p]:
                assert snap[p] == BODY, "ink 0x%X,%d lands off the bubble body" % (p % W, p // W)
                inked.append(p)
    left_ink = [p for p, v in enumerate(img) if 0 < v <= 4 and p not in set(inked)]
    assert not left_ink, "%d pixels of JP kana stroke survived" % len(left_ink)
    return kp, inked


def rows(rom):
    """[(offset, old_hex, new_hex)] for both objects."""
    img = strip_get(rom)
    cleared, inked = paint(img)
    out = []
    for off, w in OBJS:
        new = block_put(part_of(img, w, 0 if off == LEFT else 64), w, H, "chunky")
        old = rom[off:off + w * H // 2]
        assert len(new) == len(old) == w * H // 2, "0x%X span drift" % off
        out.append((off, old.hex(), new.hex()))
    return out


def grey(img):
    """The bubble's palette has never been seen, so render indices as a grey ramp."""
    from PIL import Image
    im = Image.new("L", (W, H))
    im.putdata([v * 17 for v in img])
    return im.resize((W * 5, H * 5), Image.NEAREST)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom", nargs="?", default="work/qa/pre_gfx.gba")
    ap.add_argument("--tsv")
    ap.add_argument("--png")
    ap.add_argument("--dump", metavar="PNG",
                    help="render the ROM's shipped bubble bytes, no painting")
    a = ap.parse_args()
    rom = open(a.rom, "rb").read()
    if a.dump:
        grey(strip_get(rom)).save(a.dump)
        print("dump ->", a.dump)
        return
    rs = rows(rom)
    for off, old, new in rs:
        print("0x%06X  %d B  %d bytes repainted"
              % (off, len(bytes.fromhex(old)),
                 sum(1 for x, y in zip(bytes.fromhex(old), bytes.fromhex(new)) if x != y)))
    if a.png:
        img = strip_get(rom)
        paint(img)
        grey(img).save(a.png)
        print("preview ->", a.png)
    if a.tsv:
        with open(a.tsv, "w", encoding="utf-8") as f:
            f.write("# rom_offset\told_hex\tnew_hex - rank-DOWN bubble (0x500B24 + "
                    "0x500724), chunky 4bpp, kana ink only (tools/gfx_rankdown.py)\n")
            f.write("\n".join("%d\t%s\t%s" % r for r in rs) + "\n")
        print("wrote %s (%d rows)" % (a.tsv, len(rs)))


if __name__ == "__main__":
    main()
