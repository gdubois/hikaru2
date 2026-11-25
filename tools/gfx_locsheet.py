#!/usr/bin/env python3
"""gfx_locsheet.py - render the 23 mode/location banner labels (hikago.xml
0x7E8948-0x7EEDE8, 8x4 tiles, pal4) straight out of a ROM, one label per row,
so a sheet answers "is the banner row this screen draws JP or EN art?".

    python3 tools/gfx_locsheet.py OUT.png ROM [ROM...]
"""
import os
import sys
from xml.etree import ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
XML = os.path.join(ROOT, "docs", "re", "hikago", "hikago.xml")
PAL = os.path.join(ROOT, "docs", "re", "hikago", "menu.act")
LO, HI = 0x7E8948, 0x7EEDE8


def labels():
    for g in ET.parse(XML).getroot().iter("graphic"):
        addr = int(g.findtext("addr"), 16)
        if LO <= addr <= HI:
            yield {"name": g.findtext("name"), "addr": addr,
                   "w": int(g.findtext("width")), "h": int(g.findtext("height")),
                   "pal": int(g.find("palette").get("index"))}


def render(rom, n):
    """hikago.xml slot -> PIL image, plain 4bpp planar tiles (Script.java format)."""
    from PIL import Image
    d = rom[n["addr"]:n["addr"] + n["w"] * n["h"] * 32]
    pal = open(PAL, "rb").read()
    base = n["pal"] * 48
    cols = [pal[base + c * 3:base + c * 3 + 3] for c in range(16)]
    im = Image.new("P", (n["w"] * 8, n["h"] * 8))
    im.putpalette([v for c in cols for v in c] + [0] * (768 - len(cols) * 3))
    px = im.load()
    for t in range(n["w"] * n["h"]):
        ww, hh = t % n["w"], t // n["w"]
        for j in range(8):
            for i in range(4):
                for ii in range(2):
                    px[ww * 8 + i * 2 + ii, hh * 8 + j] = (d[t * 32 + j * 4 + i] >> (ii * 4)) & 0xF
    return im


def main():
    out, roms = sys.argv[1], [open(p, "rb").read() for p in sys.argv[2:]]
    nodes = sorted(labels(), key=lambda n: n["addr"])
    from PIL import Image
    cw, ch = 128, 64  # 2x zoom of a 64x32 label
    sheet = Image.new("RGB", (len(roms) * (cw + 4), len(nodes) * (ch + 2)), (40, 40, 40))
    for r, n in enumerate(nodes):
        for c, rom in enumerate(roms):
            sheet.paste(render(rom, n).resize((cw, ch), Image.NEAREST),
                        (c * (cw + 4), r * (ch + 2)))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sheet.save(out)
    print("%s  %d labels x %d roms (left JP? order as given)" % (out, len(nodes), len(roms)))


if __name__ == "__main__":
    main()
