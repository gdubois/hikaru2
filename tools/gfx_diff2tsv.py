#!/usr/bin/env python3
"""Turn a painted ROM into a gfx stage TSV (rom_offset, old_hex, new_hex).

Every contiguous run of changed tiles becomes one row, so a repaint of a 154-tile atlas
stays reviewable. The old bytes are read from --base, which must be the ROM the stage
will be applied to (the same pipeline point), otherwise the patcher will reject the row.

    python3 tools/gfx_diff2tsv.py work/gfx/p31/painted.gba patches/gfx_link_dialog.tsv \
        --base "build/Hikaru no Go (English).gba"
"""
import argparse

ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
ap.add_argument("painted")
ap.add_argument("out")
ap.add_argument("--base", required=True, help="ROM the stage applies to")
a = ap.parse_args()

new = open(a.painted, "rb").read()
old = open(a.base, "rb").read()
assert len(new) == len(old), "different ROM sizes"

rows, start = [], None
for i in range(len(old)):
    if new[i] != old[i]:
        if start is None:
            start = i
    elif start is not None:
        rows.append((start, i))
        start = None
if start is not None:
    rows.append((start, len(old)))

with open(a.out, "w", encoding="utf-8", newline="\n") as handle:
    handle.write("# rom_offset\told_hex\tnew_hex\n")
    for lo, hi in rows:
        handle.write("%d\t%s\t%s\n" % (lo, old[lo:hi].hex(), new[lo:hi].hex()))
print("%d rows, %d bytes changed -> %s"
      % (len(rows), sum(hi - lo for lo, hi in rows), a.out))
