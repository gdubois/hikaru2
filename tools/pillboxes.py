#!/usr/bin/env python3
"""pillboxes.py - pill / menu-row rectangles for pillalign.py, from the plate stages.

pillalign.py checks a *shot* against a box table, and its docstring is strict about where
the boxes may come from: the plate stage's own data, never a rectangle eyeballed off the
picture. For the HG05 OBJ plate pairs (tools/gfx_hg05plate.py - the one composer behind the
menu bars, options rows, rules values, VS counters, collection banners, action-menu pills,
name-entry pills) that data is:

  * the HG02 record at the pair offset: item runs = the canvas bytes the stage paints, and
    each label's tile attr names the VRAM tile **slot** the pair loads into;
  * the frame's OAM: the OBJ painted from that slot gives the screen position;
  * the frame's shot PNG: used only to break ties (several OBJs ride one slot) and to name
    the ink colour as actually drawn, which is what pillalign matches.

    python3 -X utf8 tools/pillboxes.py SCRATCH.GBA --route R --frames F,F \
        --prefix work/gfx/p96 [--only pair,pair]

Prints `name kind x y w h ink` rows (kind `pill` unless the pair is a plain row list) plus
`#` notes: words whose items are not all on this frame, slots no OBJ paints (art loaded at
an unrecorded index - e.g. the name-entry gender pills), ambiguous slots, JP/EN ink mismatch.
Rows are deduplicated per (route, side, frame, pair, word); read the notes before trusting
a row, and check the box against the shot before shipping it in docs/qa/pillboxes.tsv.
The in-game capsule backgrounds (`pm_` rows) are engine chrome, not plate art: their interiors come
from tools/shared/tools/pillcapsules.py, which measures the capsule face colour in the shot.
"""
import argparse
import collections
import sys

import hg05
import gfx_hg05plate as gp
import plate_core
from PIL import Image

# (attr0 shape bits, attr1 size bits) -> (w, h); objmap.py / GBATEK sprites.md.
SIZES = {(0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64),
         (1, 0): (16, 8), (1, 1): (32, 8), (1, 2): (32, 16), (1, 3): (64, 32),
         (2, 0): (8, 16), (2, 1): (8, 32), (2, 2): (16, 32), (2, 3): (32, 64)}


def oam_entries(oam):
    """(x, y, w, h, bpp, bank, prio, tile, [vram byte offsets]) per rendered OAM entry."""
    out = []
    for i in range(len(oam) // 8):
        a0, a1, a2 = (int.from_bytes(oam[i * 8 + j * 2:i * 8 + j * 2 + 2], "little")
                      for j in (0, 1, 2))
        w, h = SIZES.get(((a0 >> 14) & 3, (a1 >> 14) & 3), (0, 0))
        if not w:
            continue                                    # shape 3 is not rendered
        if (a0 >> 8) & 1 and (a0 >> 9) & 1:              # rotation + double-size
            w, h = w * 2, h * 2
        bpp8 = (a1 >> 12) & 1
        step = 0x40 if bpp8 else 0x20
        tile = a2 & 0x3FF
        cols = w // 8
        wins = [0x10000 + (tile + ry * cols + rx) * step
                for ry in range(h // 8) for rx in range(cols)]
        out.append((a1 & 0x1FF, a0 & 0xFF, w, h, 8 if bpp8 else 4,
                    (a2 >> 10) & 3, (a2 >> 12) & 3, tile, wins))
    return out


def union(boxes):
    x0 = min(b[0] for b in boxes); y0 = min(b[1] for b in boxes)
    x1 = max(b[0] + b[2] for b in boxes); y1 = max(b[1] + b[3] for b in boxes)
    return (x0, y0, x1 - x0, y1 - y0)


def pal_rgb(pal, bank, idx):
    c = int.from_bytes(pal[512 + bank * 32 + idx * 2:514 + bank * 32 + idx * 2], "little")
    return "%02X%02X%02X" % ((c & 31) * 8, (c >> 5 & 31) * 8, (c >> 10 & 31) * 8)


def shot_counts(png, box):
    """{rgb: pixels} inside `box` of the shot (clipped; empty when the box misses it)."""
    im = Image.open(png).convert("RGB")
    x, y, w, h = box
    x1, y1 = min(x + w, im.width), min(y + h, im.height)
    if x1 <= x or y1 <= y:
        return collections.Counter()
    return collections.Counter(im.crop((max(x, 0), max(y, 0), x1, y1)).getdata())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--route", required=True)
    ap.add_argument("--frames", required=True, help="comma list of frames already dumped")
    ap.add_argument("--prefix", default="work/gfx/p96")
    ap.add_argument("--only", help="comma list of pair offsets to consider")
    a = ap.parse_args()

    rom = open(a.rom, "rb").read()
    jp = open("rom/Hikaru no Go 2 (Japan).gba", "rb").read()
    tables = {}
    for name, tbl in (("SPEC", gp.SPEC), ("TOGGLES", gp.TOGGLES),
                      ("BANDS", gp.BANDS), ("VALUES", gp.VALUES)):
        for pair in tbl:
            tables.setdefault(pair, name)
    if a.only:
        keep = {int(s, 16) for s in a.only.split(",")}
        tables = {p: t for p, t in tables.items() if p in keep}

    for frame in [int(f, 16) if f.startswith("0x") else int(f) for f in a.frames.split(",")]:
        for side in ("en", "jp"):
            src, d = (rom if side == "en" else jp), "%s/%s/%s/f%06d" % (
                a.prefix, a.route, side, frame)
            try:
                vram = open(d + "_vram.bin", "rb").read()
                oam = open(d + "_oam.bin", "rb").read()
                pal = open(d + "_palette.bin", "rb").read()
                png = d + ".png"
                Image.open(png).load()
            except OSError as e:
                print("# missing dump %s (%s)" % (d, e))
                continue
            objs = [o for o in oam_entries(oam) if o[0] < 240 and o[1] < 160]
            print("=== %s/%s f%d  (%d OBJs)" % (a.route, side, frame, len(objs)))
            for pair in sorted(tables):
                if rom[pair:pair + 4] != b"HG\x02\xcd":
                    continue
                rows, note = pair_boxes(src, vram, objs, pal, png, tables[pair], pair)
                for name, box, ink, hits, kind in rows:
                    print("%-18s %-5s %3d %3d %3d %2d %s   # pair %06X %s objs=%s"
                          % (name, kind, box[0], box[1], box[2], box[3], ink, pair,
                             tables[pair], " ".join("%d,%d,%dx%d" % (o[0], o[1], o[2], o[3])
                                                    for o in hits)))
                for n in note:
                    print("# pair %06X (%s) %s" % (pair, tables[pair], n))
    return 0


def words_of(table, pair):
    """{word: [HG05 item indices]} for one pair, from the table that owns it."""
    if table == "SPEC":
        return {w: list(idxs) for w, idxs in gp.SPEC[pair].items()}
    if table == "TOGGLES":
        return {w: [v[0], v[1]] for w, v in gp.TOGGLES[pair].items()}
    if table == "VALUES":
        w, idxs = gp.VALUES[pair]
        return {w: list(idxs)}
    out = {}
    for w, parts in gp.BANDS[pair].items():
        out[w] = sorted({p[0] for p in parts})
    return out


def pair_boxes(src, vram, objs, pal, png, table, pair):
    """(word, box, ink, objs, kind) rows plus notes for one HG02 pair on one frame."""
    labels, runs, _rb, data = hg05.parse(src, pair)
    note = []
    kind = "menu" if table == "VALUES" else "pill"

    def verify(o, roff, ln):
        if o[4] != 4:
            return True                     # 8bpp runs are not 32-byte-contiguous
        return all(vram[0x10000 + (o[7] + k) * 32:0x10000 + (o[7] + k) * 32 + 32] ==
                   src[data + roff + 32 * k:data + roff + 32 * k + 32]
                   for k in range(ln // 32))

    item_objs = []
    for i, (lab, (roff, ln)) in enumerate(zip(labels, runs)):
        slot = lab[2] & 0x3FF
        hits = [o for o in objs
                if o[7] * (2 if o[4] == 8 else 1) == slot and verify(o, roff, ln)]
        if len(hits) > 1:                   # several OBJs ride the slot: the one the shot
            best = max(hits, key=lambda o: sum(       # shows the label, not blank chrome
                n for c, n in shot_counts(png, (o[0], o[1], o[2], o[3])).most_common(2)[1:2]))
            note.append("item %d: slot %d painted by %d OBJs, kept %d,%d"
                        % (i, slot, len(hits), best[0], best[1]))
            hits = [best]
        elif not hits:
            note.append("item %d: no OBJ paints slot %d (art loaded elsewhere)" % (i, slot))
        item_objs.append(hits)

    rows = []
    for n, (name, idxs) in enumerate(words_of(table, pair).items()):
        live = [i for i in idxs if item_objs[i]]
        if not live:
            continue
        if len(live) < len(idxs):
            note.append("word %r: %d/%d items on this frame"
                        % (name or "#%d" % n, len(live), len(idxs)))
        hits = [o for i in live for o in item_objs[i]]
        box = union([(o[0], o[1], o[2], o[3]) for o in hits])
        ink = gp.INK.get(pair, plate_core.modal_ink(
            src, [(data + roff, ln) for roff, ln in (runs[i] for i in live)]))
        want = pal_rgb(pal, hits[0][5] if hits[0][4] == 4 else 0, ink)
        counts = shot_counts(png, box)
        if counts.get(tuple(int(want[i:i + 2], 16) for i in (0, 2, 4)), 0) < 4:
            modal = counts.most_common(1)[0][0]
            alt = next((c for c, k in counts.most_common()
                        if c != modal and k >= 4 and sum(abs(a - b) for a, b in zip(c, modal)) > 96),
                       None)
            if alt:
                note.append("word %r: plate ink %s absent, using shot colour %s"
                            % (name or "#%d" % n, want, "%02X%02X%02X" % alt))
                want = "%02X%02X%02X" % alt
            else:
                note.append("word %r: ink %s not in box, shot colours %s"
                            % (name or "#%d" % n, want,
                               " ".join("%02X%02X%02X:%d" % (c[0], c[1], c[2], k)
                                        for c, k in counts.most_common(5))))
        rows.append((name or "%06X#%d" % (pair, n), box, want, hits, kind))
    all_hits = [o for hits in item_objs for o in hits]
    if all_hits:
        cx, cy, cw, ch = union([(o[0], o[1], o[2], o[3]) for o in all_hits])
        note.append("canvas %d %d %d %d (%d/%d items painted)"
                    % (cx, cy, cw, ch, len([h for h in item_objs if h]), len(labels)))
    return rows, note


if __name__ == "__main__":
    sys.exit(main())
