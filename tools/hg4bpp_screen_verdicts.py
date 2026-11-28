#!/usr/bin/env python3
"""hg4bpp_screen_verdicts.py - gid-keyed --verdicts file for the screen-bounded pass.

    python3 -X utf8 tools/hg4bpp_screen_verdicts.py --groups work/hgscan2/groups.tsv
        --classes CLASSES.tsv [--default not-on-screen] --out VERDICTS.tsv

`--classes` is `offset<TAB>class<TAB>note` for the RECORDS the screen probes attributed
(tools/screen_attribute.py). A group's records hold identical tile sets, so one attributed
offset decides the whole group; every group nothing was attributed to takes `--default`
plus the frames that probed it, keeping any pixel fact the sheet run already recorded in
its note. Feed the result to `tools/hg4bpp_sheets.py --verdicts` - it rewrites
adjudication.tsv with one row per record.
"""
import argparse
import os
import sys


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--groups", required=True)
    ap.add_argument("--classes", required=True, help="offset<TAB>class<TAB>note")
    ap.add_argument("--default", default="not-on-screen")
    ap.add_argument("--default-note", default="")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    wanted = {}
    for ln in open(a.classes, encoding="utf-8"):
        p = ln.rstrip("\n").split("\t")
        if len(p) >= 2 and p[0].startswith("0x"):
            wanted[p[0].upper()] = (p[1], p[2] if len(p) > 2 else "")

    n = covered = 0
    with open(a.out, "w", encoding="utf-8") as fh:
        for ln in open(a.groups, encoding="utf-8").read().splitlines()[1:]:
            p = ln.split("\t")
            gid, offs, old_note = p[0], [o.upper() for o in p[10].split(",")], p[12] if len(p) > 12 else ""
            hits = [wanted[o] for o in offs if o in wanted]
            n += 1
            if hits:
                covered += 1
                cls, note = hits[0]
                fh.write("%s\t%s\t%s\n" % (gid, cls, note))
            else:
                note = a.default_note + ("; auto: " + old_note if old_note else "")
                fh.write("%s\t%s\t%s\n" % (gid, a.default, note))
    print("%d groups -> %d screen-classified, %d %s" % (n, covered, n - covered, a.default))
    return 0


if __name__ == "__main__":
    sys.exit(main())
