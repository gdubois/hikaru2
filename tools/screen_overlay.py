#!/usr/bin/env python3
"""screen_overlay.py - number every attributed record's on-screen box on the probe shots.

    python3 -X utf8 tools/screen_overlay.py [SCREEN ...] [--probes tools/probes]
        [--out tools/probes/_overlay] [--zoom 2] [--max-area 12800]

The eye pass for the screen-bounded 4bpp verdicts needs to know WHICH record paints the
Japanese word it is looking at. tools/screen_attribute.py already knows each record's
union OBJ box per frame, so this draws those boxes on the frame's shot (zoomed NEAREST,
one contact sheet per screen) and writes legend.tsv: `screen frame n offset gid box`.
Big boxes (scenery/sprites over `--max-area` px) are skipped - the eye reads them with
tools/hg4bpp_zoom.py instead, and a wall of overlapping numbers says nothing.
"""
import argparse
import os
import sys

from PIL import Image, ImageDraw, ImageFont

TOOLS = os.path.dirname(os.path.abspath(__file__))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("screens", nargs="*", help="blank = every screen dir under --probes")
    ap.add_argument("--probes", default=os.path.join(TOOLS, "probes"))
    ap.add_argument("--out", default=os.path.join(TOOLS, "probes", "_overlay"))
    ap.add_argument("--zoom", type=int, default=2)
    ap.add_argument("--max-area", type=int, default=12800, help="skip boxes bigger than this")
    ap.add_argument("--cols", type=int, default=3, help="frames per contact-sheet row")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    rows = [ln.split("\t") for ln in
            open(os.path.join(a.probes, "attribution.tsv"), encoding="utf-8").read().splitlines()[1:]]
    grp = [ln.split("\t") for ln in
           open(os.path.join(TOOLS, "..", "work", "hgscan2", "groups.tsv"), encoding="utf-8").read().splitlines()[1:]]
    gid_of = {o: p[0] for p in grp for o in p[10].split(",")}
    by_frame = {}
    for r in rows:
        if r[9]:
            by_frame.setdefault((r[0], int(r[1])), []).append(r)

    font = ImageFont.load_default(size=13)
    screens = a.screens or sorted({r[0] for r in rows})
    legend = open(os.path.join(a.out, "legend.tsv"), "w", encoding="utf-8")
    legend.write("screen\tframe\tn\toffset\tgid\tbox\n")
    for screen in screens:
        d = os.path.join(a.probes, screen)
        frames = sorted(int(f.split("_")[0][1:]) for f in os.listdir(d)
                        if f.endswith("_vramfull.bin"))
        shots, nmax = [], 0
        for fr in frames:
            png = next((f for f in os.listdir(d) if "_f%06d.png" % fr in f), None)
            if not png:
                continue
            im = Image.open(os.path.join(d, png)).convert("RGB").resize(
                (240 * a.zoom, 160 * a.zoom), Image.NEAREST)
            dr = ImageDraw.Draw(im)
            for n, r in enumerate(sorted(by_frame.get((screen, fr), []),
                                         key=lambda r: -int(r[4])), 1):
                x0, y0, x1, y1 = (int(v) for v in r[9].split(","))
                if (x1 - x0) * (y1 - y0) > a.max_area:
                    continue
                dr.rectangle([x0 * a.zoom, y0 * a.zoom, x1 * a.zoom - 1, y1 * a.zoom - 1],
                             outline=(255, 40, 40), width=1)
                tag = str(n)
                dr.rectangle([x0 * a.zoom, max(0, y0 * a.zoom - 11),
                              x0 * a.zoom + 7 + 6 * len(tag), y0 * a.zoom], fill=(255, 40, 40))
                dr.text((x0 * a.zoom + 3, max(0, y0 * a.zoom - 11)), tag, fill=(255, 255, 255),
                        font=font)
                legend.write("%s\t%d\t%d\t%s\t%s\t%s\n"
                             % (screen, fr, n, r[2], gid_of.get(r[2], "?"), r[9]))
                nmax = max(nmax, n)
            dr.text((2, 2), "f%d  n1-%d" % (fr, nmax), fill=(255, 255, 0), font=font)
            shots.append(im)
        if not shots:
            continue
        cols = min(a.cols, len(shots))
        rowsn = -(-len(shots) // cols)
        sheet = Image.new("RGB", (cols * 240 * a.zoom, rowsn * 160 * a.zoom), 12)
        for i, im in enumerate(shots):
            sheet.paste(im, (i % cols * 240 * a.zoom, i // cols * 160 * a.zoom))
        p = os.path.join(a.out, "%s.png" % screen)
        sheet.save(p)
        print("%-19s %d frames -> %s" % (screen, len(shots), p))
    legend.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
