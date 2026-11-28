#!/usr/bin/env python3
"""hg4bpp_shortlist.py - verdict rows for pass 60's 24-record shortlist, from bytes.

Pass 60 listed 24 records as the JP leftovers an English stage does not touch. This script
answers, per record and with no opinion in the middle:
  * is the shipped payload byte-identical to the JP ROM's record at the same offset?
    (identical -> the shipped pixels ARE the Japanese art; different -> an English stage
     repainted it, which the stage cross-check should also name)
  * does it hold glyph-like tiles at all (the shape test hg4bpp_sheets uses)?
  * which stage ranges touch it?
Output is a `gid<TAB>class<TAB>note` TSV for `hg4bpp_sheets --verdicts`, plus the same facts
printed for the eye. Class stays empty where the bytes cannot say (an unchanged JP tile set
still has to be read to be called text); those rows carry the note instead.

    python3 -X utf8 tools/hg4bpp_shortlist.py "build/Hikaru no Go 2 (English).gba" \\
        "rom/Hikaru no Go 2 (Japan).gba" --dump work/hgscan2 --jpdump work/hgscan-jp \\
        --out work/hgscan2/verdicts.tsv
"""
import argparse
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(TOOLS, "shared", "tools"))
from hg4bpp_sheets import payload, stage_runs, glyph_like      # noqa: E402

# pass 60's shortlist: the 5 g02 title records (8bpp, already read on screen), the 3 tab
# words, 2 tab strips, 10 panel rows, the file-select bar. The 3 campaign "glyph pools"
# (0x99C2E0 / 0x98DE78 / 0x993A78) were dropped after the pass-63 adjudication: they are
# chrome, a blank bar and the name-box/コナミ tiles - no campaign lettering (pass 69).
SHORTLIST = [0xEEEA54, 0xEECF04, 0xEEB0F4, 0xEE8AD8, 0xEE96E4,
             0x829510, 0x829690, 0x8299D8, 0x829D50, 0x82ABB0,
             0x834B28, 0x834CA8, 0x834DA8, 0x834EA8, 0x835068,
             0x8374C8, 0x837680, 0x8377B8, 0x83C908, 0x83CA88,
             0xEDB000]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("jprom")
    ap.add_argument("--dump", required=True)
    ap.add_argument("--jpdump", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rom, jp = open(a.rom, "rb").read(), open(a.jprom, "rb").read()
    runs = stage_runs(os.path.join(TOOLS, "..", "patches"))
    rows = {ln.split("\t")[0]: ln.split("\t")
            for ln in open(os.path.join(a.dump, "index.tsv"), encoding="utf-8").read().splitlines()[1:]}
    jprows = {ln.split("\t")[0]: ln.split("\t")
              for ln in open(os.path.join(a.jpdump, "index.tsv"), encoding="utf-8").read().splitlines()[1:]}
    groups = {}
    for ln in open(os.path.join(a.dump, "groups.tsv"), encoding="utf-8").read().splitlines()[1:]:
        p = ln.split("\t")
        for off in p[10].split(","):
            groups[off] = p

    with open(a.out, "w", encoding="utf-8") as fh:
        for off in SHORTLIST:
            key = "0x%06X" % off
            en, jpr = rows.get(key), jprows.get(key)
            if not en:
                print("%s: not in the dump" % key)
                continue
            kind, bpp, dec = en[1], int(en[3]), int(en[4])
            tiles, spans = payload(rom, off, kind, bpp, dec)
            staged = sorted({n for n, s, e in runs
                             for s0, e0 in spans if s < e0 and e > s0})
            same = "?"
            if jpr and jpr[1] == kind and int(jpr[3]) == bpp:
                jt, _ = payload(jp, off, kind, bpp, int(jpr[4]))
                same = "identical to JP" if [tuple(t) for t in tiles] == \
                       [tuple(t) for t in jt] else "REPAINTED (differs from JP)"
            px = [v for t in tiles for v in t]
            modal = max(set(px), key=px.count) if px else 0
            ng = sum(1 for t in tiles if glyph_like(t, modal))
            note = "%s; %d tiles, %d glyph-like; %s" % (
                same, len(tiles), ng, "stage " + ",".join(staged) if staged else "no stage")
            cls = ""
            if same.startswith("REPAINTED") or staged:
                cls = "legible-EN-or-neutral"
            print("%s %-6s %-28s %s" % (key, kind, same, note))
            g = groups.get(key)
            if g:
                fh.write("%s\t%s\t%s\n" % (g[0], cls, note))
    print("wrote", a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
