#!/usr/bin/env python3
"""hg4bpp_sheets.py - one readable sheet per DISTINCT 4bpp content of an hgscan dump.

    python3 -X utf8 tools/hg4bpp_sheets.py ROM --dump DIR [--tile-px 3] [--wrap 40]
    python3 -X utf8 tools/hg4bpp_sheets.py ROM --dump DIR --verdicts GROUPS.tsv

Why not read `DIR/montage_*.png` straight: the ROM copies art pools constantly, so the
1,455 4bpp records of the pass-60 dump are far fewer different pictures (pass 60 measured
1,615 records down to 434 contents), and a sheet of whole record PNGs wraps at 128 tiles
per row - 2048 px across, which displays at ~0.5x and eats an 8 px glyph. This tool

  * rebuilds every record's payload with the package's own grammar (`hgscan.tiles_chunky4`,
    HG05 run base = header+16+8*count) and groups records by their DISTINCT tiles: the ROM
    re-streams one pool with different padding and arrangement constantly, and a tile set
    carries the same glyph inventory however it is laid out, so it takes one verdict and is
    rendered once;
  * picks each group's palette the way `hgscan --pal-bank auto` does and logs the bank, so
    the sheet and the dump agree and a mushy bank is nameable;
  * intersects each record's payload spans with every `patches/gfx_*.tsv` stage run
    (`offset<TAB>old<TAB>new`, run length = len(old)/2) - the shipped-coverage column pass
    60 computed by hand;
  * claims `no-text` automatically ONLY where the pixels prove it (no tile of the group has a
    glyph-like ink pattern - flat plate bodies, gradients, 1-px chrome), and orders the sheets
    so the few-colour label pools, the likely Japanese carriers, come first;
  * writes DIR/groups.tsv (gid, kind, copies, distinct/raw tiles, distinct indices, ink share,
    bank, the stages that touch it, offsets, then `class`/`note` - filled for the auto rows,
    empty for the eye pass), DIR/sheets/sheet_NN.png (every group needing an eye verdict at
    `--tile-px` zoom, `--wrap` tiles per row, gid / copy count / offsets / stage names burned
    above it), and from `--verdicts` DIR/adjudication.tsv: one row PER record - offset, kind,
    tiles, staged, class, note.

Verdict vocabulary: `legible-JP-text` (readable kana/kanji in the shipped pixels),
`legible-EN-or-neutral` (readable Latin/numeric text, or depictive non-letter art - plates,
sprites, scenery), `no-text` (nothing to read: uniform, padding, gradients, 1-px chrome).
The ROM handed to this tool is the BUILT English image, so a record shows what ships.
"""
import argparse
import collections
import glob
import hashlib
import os
import struct
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))

sys.path.insert(0, os.path.join(TOOLS, "shared", "tools"))
from hgscan import (lz77, pal_banks, bank_lums, best_bank,          # noqa: E402
                    tiles_chunky4, tiles_8bpp, tiles_4bpp)

import numpy as np                                                     # noqa: E402
from PIL import Image, ImageDraw, ImageFont                            # noqa: E402


def stage_runs(patch_dir):
    """[(stage_name, start, end)] for every row of every patches/gfx_*.tsv stage."""
    runs = []
    for path in sorted(glob.glob(os.path.join(patch_dir, "gfx_*.tsv"))):
        name = os.path.basename(path)[:-4]
        for ln in open(path, encoding="utf-8"):
            if ln.startswith("#") or not ln.strip():
                continue
            off, old = ln.split("\t")[:2]
            runs.append((name, int(off), int(off) + len(old.strip()) // 2))
    return runs


def payload(rom, off, kind, bpp, decoded):
    """(tiles, payload_spans) with the package's container grammar (hgscan's own). The run
    COUNT comes from the header, not from index.tsv's `blocks` column, which is a tile count
    for hg05 - using it as a run count walks off into the cart and never comes back."""
    if kind == "hg04":
        cnt = struct.unpack_from("<H", rom, off + 4)[0]
        pay = rom[off + 16:off + 16 + cnt * 64]
        return (tiles_8bpp(pay) if bpp == 8 else tiles_chunky4(pay)), \
               [(off + 16, off + 16 + cnt * 64)]
    if kind == "hg05":
        cnt = struct.unpack_from("<H", rom, off + 4)[0]
        base = off + 16 + 8 * cnt          # runs are relative to the run-table end
        spans, pay = [], b""
        for o, ln in struct.iter_unpack("<II", rom[off + 16:off + 16 + 8 * cnt]):
            if ln % 32 or base + o + ln > len(rom):
                return [], [(off, base)]  # the same reject hgscan calls hg05-bad
            spans.append((base + o, base + o + ln))
            pay += rom[base + o:base + o + ln]
        return tiles_chunky4(pay), spans
    if kind in ("lz4", "lz8"):
        got = lz77(rom, off)
        if not got:
            return [], [(off, off + 4)]
        data, nxt = got
        return (tiles_8bpp(data) if bpp == 8 else tiles_4bpp(data)), [(off, nxt)]
    data = rom[off:off + decoded]
    return (tiles_8bpp(data) if bpp == 8 else tiles_4bpp(data)), [(off, off + decoded)]


def render(tiles, pal, k, wrap):
    """tiles -> an RGB sheet fragment: `wrap` tiles per row, zoomed `k`x (NEAREST)."""
    n = len(tiles)
    cols = max(1, min(wrap, n))
    grid = np.zeros(((n + cols - 1) // cols * 8, cols * 8), np.int16)
    for i, t in enumerate(tiles):
        a = np.array(t, np.int16).reshape(-1)
        if a.size < 64:
            a = np.pad(a, (0, 64 - a.size))
        grid[i // cols * 8:i // cols * 8 + 8, (i % cols) * 8:(i % cols) * 8 + 8] = a.reshape(8, 8)
    lut = np.array([pal[v] if v < len(pal) else (v * 16 % 256,) * 3 for v in range(256)],
                   np.uint8)
    im = Image.fromarray(lut[grid])
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


def glyph_like(t, modal):
    """a tile that could be part of a letter: minority ink (the record's modal index is the
    ground) covering 4-90% of the tile, spanning >= 2 rows AND >= 2 columns, with >= 4 ink
    runs. Solid plate bodies, gradients and 1-px border lines fail it, so a group with no
    glyph-like tile has nothing to read - a pixel fact, not a guess. It over-flags on purpose:
    a flagged chrome tile only costs an eye pass, an unflagged glyph hides Japanese."""
    a = np.array(t, np.uint8).reshape(8, 8)
    ink = a != modal
    if not (0.04 <= ink.mean() <= 0.9) or ink.any(axis=1).sum() < 2 or ink.any(axis=0).sum() < 2:
        return False
    pad = np.zeros((9, 9), bool)
    pad[1:, 1:] = ink
    runs = int(((~pad[:, :-1]) & pad[:, 1:]).sum() + ((~pad[:-1, :]) & pad[1:, :]).sum())
    return runs >= 4


def tile_chars(b):
    """one 8x8 tile as 64 printable chars: its most common index is `.` (the ground), the
    others rank by frequency (`#` the ink, then `+ * = % @`). A glyph in text survives any
    sheet down-scaling, and the eye can scan 10 tiles per band far faster than a PNG."""
    rank = {v: i for i, (v, _) in enumerate(collections.Counter(b).most_common())}
    return [".#+*=%@^&"[min(rank[v], 8)] for v in b]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--dump", required=True, help="an hgscan output dir (index.tsv)")
    ap.add_argument("--patches", default=os.path.join(TOOLS, "..", "patches"))
    ap.add_argument("--tile-px", type=int, default=3, help="zoom of the sheet tiles")
    ap.add_argument("--wrap", type=int, default=40, help="tiles per sheet row")
    ap.add_argument("--sheet", type=int, default=1000, help="sheet side, px")
    ap.add_argument("--kinds", default="hg05,hg04,raw,lz4")
    ap.add_argument("--bpp", type=int, default=4, help="the pass-60 gap: 4bpp records only")
    ap.add_argument("--verdicts", help="gid<TAB>class<TAB>note TSV overrides -> adjudication.tsv")
    ap.add_argument("--tiles", help="tile-class TSV (id or id-id<TAB>class) derives each group's "
                                    "class from the tiles it holds")
    ap.add_argument("--dict", metavar="PATH", help="write the numbered tile dictionary (bands of "
                                                   "10 tiles in text) plus one line per group")
    ap.add_argument("--only", help="comma list of record offsets to consider")
    ap.add_argument("--jpdump", help="an hgscan dump of the UNPATCHED JP ROM: every group gets a "
                                     "jp count - tiles found nowhere in JP are art the English "
                                     "stages painted, which settles their class without the eye")
    ap.add_argument("--jprom", help="the JP ROM that --jpdump was made from")
    a = ap.parse_args()
    rom = open(a.rom, "rb").read()
    jp = open(a.jprom, "rb").read() if a.jprom else None
    runs = stage_runs(a.patches)
    banks = pal_banks(rom)
    lums = bank_lums(banks)
    kinds = a.kinds.split(",")
    jp_tiles = set()
    if jp and a.jpdump:
        for ln in open(os.path.join(a.jpdump, "index.tsv"), encoding="utf-8").read().splitlines()[1:]:
            off_s, kind, blocks, bpp, dec, png, note = ln.split("\t")
            if kind in kinds and int(bpp) == a.bpp:
                jp_tiles.update(bytes(t) for t in payload(jp, int(off_s, 16), kind, bpp, int(dec))[0])
        print("JP baseline: %d distinct 4bpp tiles in %s" % (len(jp_tiles), a.jpdump))

    groups, order = {}, []
    only = {int(o, 16) for o in a.only.split(",")} if a.only else None
    for ln in open(os.path.join(a.dump, "index.tsv"), encoding="utf-8").read().splitlines()[1:]:
        off_s, kind, blocks, bpp, dec, png, note = ln.split("\t")
        if kind not in kinds or int(bpp) != a.bpp:
            continue
        off, dec = int(off_s, 16), int(dec)
        if only is not None and off not in only:
            continue
        tiles, spans = payload(rom, off, kind, bpp, dec)
        # group on the DISTINCT tiles, not the payload bytes: the ROM re-streams the same
        # pool with different padding/arrangement constantly (pass 60's 1,615 -> 434), and a
        # tile set carries the same glyph inventory however it is laid out, so it takes one
        # verdict. Each group renders its distinct tiles once.
        uniq = sorted({tuple(t) for t in tiles})
        sig = hashlib.sha1(b"".join(bytes(t) for t in uniq)).hexdigest() if uniq else "!" + note
        staged = sorted({n for n, s, e in runs
                         for s0, e0 in spans if s < e0 and e > s0})
        g = groups.get(sig)
        if g is None:
            g = groups[sig] = {"gid": len(order), "kind": kind, "offs": [], "png": png,
                               "tiles": [list(t) for t in uniq], "n": len(tiles),
                               "jp": sum(1 for t in uniq if bytes(t) in jp_tiles),
                               "staged": set(staged)}
            order.append(sig)
        g["offs"].append(off)
        g["staged"] |= set(staged)

    stats = {}
    for sig in order:
        g = groups[sig]
        px = [v for t in g["tiles"] for v in t]
        cnt = {}
        for v in px:
            cnt[v] = cnt.get(v, 0) + 1
        modal = max(cnt, key=cnt.get) if cnt else 0
        top = max(cnt.values()) if cnt else 0
        bank = best_bank(g["tiles"], banks, lums) if cnt else 0
        nidx = len(cnt)
        stats[sig] = (nidx, round(1 - top / max(1, len(px)), 3), bank)
        # `no-text` is claimed only where the pixels PROVE it: no tile of the group has a
        # glyph-like ink pattern at all (flat plate bodies, gradients, 1-px chrome). Every
        # other group waits for the eye pass, so a Japanese label can never be auto-buried.
        # `flag` orders the sheets only: label pools paint minority ink over 2-5 colours,
        # scenery and sprites use more, so a many-coloured group is the less likely carrier.
        nglyph = sum(1 for t in g["tiles"] if glyph_like(t, modal))
        g["cls"] = "no-text" if not nglyph else ""
        g["note"] = "" if nglyph else "no glyph-like tile (%d tiles, %d indices, ink %s)" % (
            len(g["tiles"]), nidx, stats[sig][1])
        g["flag"] = bool(nglyph) and nidx <= 5
        # Provenance, not opinion: none of these tiles exists anywhere in the JP dump, so the
        # shipped bytes are art the English stages wrote - English by construction.
        if jp_tiles and not g["cls"] and g["jp"] == 0:
            g["cls"] = "legible-EN-or-neutral"
            g["note"] = ("painted by the shipped English stages: %d tiles, none in the JP dump"
                         % len(g["tiles"]))


    # ---- the tile dictionary: every distinct 8x8 tile of a group that still needs an eye
    #      verdict, numbered once. The groups the pixels already settled (no glyph-like tile)
    #      keep their auto class and stay out of the dictionary.
    tid, tlist = {}, []
    for sig in order:
        if groups[sig]["cls"]:
            continue
        for t in groups[sig]["tiles"]:
            k = bytes(t)
            if k not in tid:
                tid[k] = len(tlist)
                tlist.append(k)
    if a.dict:
        with open(a.dict, "w", encoding="utf-8") as fh:
            fh.write("# TILE DICTIONARY (%d distinct tiles). '.' = the tile's most common index "
                     "(its ground), '#' the next most common (the ink), then + * = %% @ ^ &. "
                     "Bands of 10 tiles; the id row sits above each band.\n" % len(tlist))
            for i in range(0, len(tlist), 10):
                band = tlist[i:i + 10]
                ch = [tile_chars(b) for b in band]
                fh.write("ids" + "".join("%9d" % tid[b] for b in band) + "\n")
                for y in range(8):
                    fh.write("   " + "".join(" " + "".join(c[y * 8 + x] for x in range(8))
                                             for c in ch) + "\n")
            fh.write("\n# GROUPS: gid kind xcopies offsets [stages] tiles -> dictionary ids\n"
                     "# (`auto no-text' = settled by the pixels: the group holds no glyph-like tile)\n")
            for sig in order:
                g = groups[sig]
                fh.write("#%d %s x%d %s %s %s\n"
                         % (g["gid"], g["kind"], len(g["offs"]),
                            ",".join("0x%06X" % o for o in g["offs"][:8]),
                            " ".join(sorted(g["staged"])),
                            "auto no-text" if g["cls"] else
                            "ids:" + " ".join(str(tid[bytes(t)]) for t in g["tiles"])))
        print("tile dictionary: %d distinct tiles -> %s" % (len(tlist), a.dict))

    # ---- tile classes (the eye pass over the dictionary) derive each group's class:
    #      a group is as textual as the most textual tile it holds. A group with a tile that
    #      carries no annotation stays empty - nothing gets a class it has not been shown.
    if a.tiles:
        tc = {}
        for ln in open(a.tiles, encoding="utf-8"):
            p = ln.rstrip("\n").split("\t")
            if len(p) < 2 or p[0].startswith("#"):
                continue
            lo, _, hi = p[0].partition("-")
            for i in range(int(lo), int(hi or lo) + 1):
                tc[i] = p[1]
        rank = {"legible-JP-text": 3, "legible-EN-or-neutral": 2, "no-text": 1}
        for sig in order:
            g = groups[sig]
            ids = [tid[bytes(t)] for t in g["tiles"]]
            if not ids or any(i not in tc for i in ids):
                continue
            best = max((tc[i] for i in ids), key=lambda c: rank.get(c, 0))
            if not g["cls"] or rank.get(best, 0) > rank.get(g["cls"], 0):
                g["cls"] = best
                g["note"] = "tiles " + ",".join(str(i) for i in ids[:8]) + \
                            ("(+%d more)" % (len(ids) - 8) if len(ids) > 8 else "")
    gpath = os.path.join(a.dump, "groups.tsv")
    with open(gpath, "w", encoding="utf-8") as fh:
        fh.write("gid\tkind\tcopies\ttiles\traw\tindices\tink\tbank\tstaged\tjp\toffsets\tclass\tnote\n")
        for sig in order:
            g, (nidx, ink, bank) = groups[sig], stats[sig]
            fh.write("%d\t%s\t%d\t%d\t%d\t%d\t%s\t%d\t%s\t%d\t%s\t%s\t%s\n"
                     % (g["gid"], g["kind"], len(g["offs"]), len(g["tiles"]), g["n"], nidx,
                        ink, bank, ",".join(sorted(g["staged"])), g["jp"],
                        ",".join("0x%06X" % o for o in g["offs"]), g["cls"], g["note"]))
    print("%d groups over %d records -> %s (%d settled by the pixels/JP baseline, %d need an eye verdict)"
          % (len(order), sum(len(groups[s]["offs"]) for s in order), gpath,
             sum(1 for s in order if groups[s]["cls"]), sum(1 for s in order if not groups[s]["cls"])))

    if a.verdicts:
        cls = {}
        for ln in open(a.verdicts, encoding="utf-8"):
            p = ln.rstrip("\n").split("\t")
            if p[:1] and p[0].isdigit():
                cls[int(p[0])] = (p[1], p[2] if len(p) > 2 else "")
        out = os.path.join(a.dump, "adjudication.tsv")
        with open(out, "w", encoding="utf-8") as fh:
            fh.write("offset\tkind\ttiles\tjp\tstaged\tclass\tnote\n")
            missing = []
            for sig in order:
                g = groups[sig]
                c, n = cls.get(g["gid"], (g["cls"], g["note"]))
                if not c:
                    missing.append(g["gid"])
                for off in g["offs"]:
                    fh.write("0x%06X\t%s\t%d\t%d\t%s\t%s\t%s\n"
                             % (off, g["kind"], g["n"], g["jp"],
                                ",".join(sorted(g["staged"])), c, n))
        print("wrote %s; groups without a verdict: %s"
              % (out, missing or "none"))
        return 0

    font = ImageFont.load_default(size=13)
    sdir = os.path.join(a.dump, "sheets")
    os.makedirs(sdir, exist_ok=True)
    for old in glob.glob(os.path.join(sdir, "sheet_*.png")):
        os.remove(old)                        # stale sheets would read like fresh verdicts
    S = a.sheet
    LAB = 18
    n_sheet, first, last, ranges = 0, None, None, []
    sheet = Image.new("RGB", (S, S), 24)
    dr = ImageDraw.Draw(sheet)
    x = y = rowh = 0
    for sig in sorted(order, key=lambda s: (not groups[s]["flag"], -stats[s][0],
                                            groups[s]["gid"])):
        g = groups[sig]
        if not g["tiles"] or g["cls"]:        # auto-classed groups need no sheet
            continue
        im = render(g["tiles"], banks[stats[sig][2]], a.tile_px, a.wrap)
        lab = "#%d x%d %s %s" % (
            g["gid"], len(g["offs"]), " ".join("0x%06X" % o for o in g["offs"][:2]),
            ",".join(sorted(g["staged"])))
        if im.width > S or im.height > S - LAB:      # oversized group: fit, never clip
            s = min(S / im.width, (S - LAB) / im.height)
            im = im.resize((int(im.width * s), int(im.height * s)), Image.NEAREST)
        w = int(max(im.width, dr.textlength(lab, font=font))) + 10
        if x + w > S or first is None:
            x, y, rowh = 0, y + LAB + rowh + 10, 0
        if y + LAB + im.height > S:
            sheet.save(os.path.join(sdir, "sheet_%02d.png" % n_sheet))
            ranges.append("sheet_%02d: gids %s-%s" % (n_sheet, first, last))
            n_sheet += 1
            sheet = Image.new("RGB", (S, S), 24)
            dr = ImageDraw.Draw(sheet)
            x, y, rowh, first = 0, 0, 0, None
        if first is None:
            first = g["gid"]
        last = g["gid"]
        dr.text((x, y), lab, fill=(250, 250, 250), font=font)
        sheet.paste(im, (x, y + LAB))
        x += w
        rowh = max(rowh, im.height)
    sheet.save(os.path.join(sdir, "sheet_%02d.png" % n_sheet))
    ranges.append("sheet_%02d: gids %s-%s" % (n_sheet, first, last))
    print("wrote %d sheet(s) in %s" % (n_sheet + 1, sdir))
    print("\n".join(ranges))
    return 0


if __name__ == "__main__":
    sys.exit(main())
