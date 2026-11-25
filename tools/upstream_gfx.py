#!/usr/bin/env python3
"""upstream_gfx.py - the v0.3 graphics slots, from docs/re/hikago/hikago.xml.

Upstream's Script.java (same folder) inserts/extracts graphics as plain GBA 4bpp
planar tiles at `<addr>` with `width`x`height` in *tiles*, palette `menu.act`
(768 B = 16 banks x 16 colours x 3-byte RGB). Their English art lives in
graphics/_<name>.bmp, so the node list is a ready-made slot map for the screens
they already did - and the format the rest of the graphics work has to match.

commands:
  slots                 list every <graphic> node (addr, size, insert present)
  pack NAME             write work/qa/upstream/NAME.rom with the node's tile bytes
  find NAME [ROM...]    locate the packed bytes in the ROM(s) (default build + jp)
  dump NAME [ROM]       render the node's bytes from the ROM as a PNG (needs PIL)
"""
import os, re, sys
from xml.etree import ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
XML = os.path.join(ROOT, "docs", "re", "hikago", "hikago.xml")
ART = os.path.join(ROOT, "docs", "re", "hikago", "graphics")
PAL = os.path.join(ROOT, "docs", "re", "hikago", "menu.act")


def nodes():
    out = []
    for g in ET.parse(XML).getroot().iter("graphic"):
        out.append({
            "name": g.findtext("name"),
            "addr": int(g.findtext("addr"), 16),
            "w": int(g.findtext("width")),
            "h": int(g.findtext("height")),
            "pal": g.find("palette").get("index"),
        })
    return out


def node(name):
    for n in nodes():
        if n["name"] == name:
            return n
    raise SystemExit("no <graphic> named %r" % name)


def pack(n):
    """BMP -> 4bpp planar tile bytes, exactly Script.java writeGraphic."""
    from PIL import Image
    src = os.path.join(ART, "_" + n["name"] + ".bmp")
    im = Image.open(src).convert("P")
    px = im.load()
    w, h = n["w"] * 8, n["h"] * 8
    d = bytearray((n["w"] * n["h"]) * 32)
    for hh in range(n["h"]):
        for ww in range(n["w"]):
            t = (ww + hh * n["w"]) * 32
            for j in range(8):
                for i in range(4):
                    for ii in range(2):
                        v = px[ww * 8 + i * 2 + ii, hh * 8 + j] & 0xF
                        d[t + j * 4 + i] |= v << (ii * 4)
    return bytes(d), src


def bmp_index(src):
    from PIL import Image
    im = Image.open(src).convert("P")
    return im.getpalette() or []


def main():
    args = sys.argv[1:]
    if not args:
        raise SystemExit(__doc__)
    cmd = args[0]
    if cmd == "slots":
        for n in sorted(nodes(), key=lambda n: n["addr"]):
            ins = os.path.exists(os.path.join(ART, "_%s.bmp" % n["name"]))
            print("%06X %-15s %2dx%-2d tiles pal%-2s insert=%s"
                  % (n["addr"], n["name"], n["w"], n["h"], n["pal"], ins))
        return
    name = args[1]
    n = node(name)
    if cmd == "pack":
        d, src = pack(n)
        os.makedirs(os.path.join(ROOT, "work", "qa", "upstream"), exist_ok=True)
        out = os.path.join(ROOT, "work", "qa", "upstream", name + ".rom")
        open(out, "wb").write(d)
        print("%s: %d B from %s (node addr %06X)" % (out, len(d), src, n["addr"]))
    elif cmd == "find":
        d, _ = pack(n)
        roms = args[2:] or ["build/Hikaru no Go (English).gba",
                            "rom/Hikaru no Go (Japan).gba"]
        for r in roms:
            if not os.path.exists(r):
                print("%-40s skipped (missing)" % r)
                continue
            rom = open(r, "rb").read()
            hits = []
            at = 0
            while True:
                i = rom.find(d, at)
                if i < 0:
                    break
                hits.append(i)
                at = i + 1
            print("%-40s node %06X  hits: %s"
                  % (r, n["addr"], " ".join("0x%X" % h for h in hits) or "none"))
    elif cmd == "dump":
        from PIL import Image
        rom = open(args[2] if len(args) > 2 else
                   "build/Hikaru no Go (English).gba", "rb").read()
        d = rom[n["addr"]:n["addr"] + n["w"] * n["h"] * 32]
        pal = open(PAL, "rb").read()
        base = int(n["pal"]) * 48
        cols = []
        for c in range(16):
            r, g, b = pal[base + c * 3:base + c * 3 + 3]
            cols.append((r, g, b))
        im = Image.new("P", (n["w"] * 8, n["h"] * 8))
        im.putpalette([v for c in cols for v in c] + [0] * (768 - len(cols) * 3))
        px = im.load()
        for t in range(n["w"] * n["h"]):
            ww, hh = t % n["w"], t // n["w"]
            for j in range(8):
                for i in range(4):
                    for ii in range(2):
                        px[ww * 8 + i * 2 + ii, hh * 8 + j] = \
                            (d[t * 32 + j * 4 + i] >> (ii * 4)) & 0xF
        out = os.path.join(ROOT, "work", "qa", "upstream_%s.png" % name)
        im.resize((n["w"] * 24, n["h"] * 24), Image.NEAREST).save(out)
        print("%s <- %06X %dx%d tiles pal%s" % (out, n["addr"], n["w"], n["h"], n["pal"]))
    else:
        raise SystemExit("unknown command " + cmd)


main()
