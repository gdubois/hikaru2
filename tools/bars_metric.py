#!/usr/bin/env python3
"""bars_metric.py - pass 207 discriminator metric on pill band grabs.

Reads ramgrab WRAM bins and decodes the pill drawer band (0x020329B8 + slot*64,
16 rows x 4 B per slot, pass-174 layout) with the bars metric Main named:
distinct rows vs repetition, and where the ink nibbles sit per row.

    python3 tools/bars_metric.py work/p207/e15/f1200_wram.bin work/p207/ref/f1200_wram.bin

Bar signature (pass 198 shipped): the same 4 B row value repeats (x3+) and/or
ink lands outside n0-n5 (the drawer-consumed nibbles), which paints vertical
bars. A repaired restage shows distinct per-row values with ink inside n0-n5.
"""
import sys

BAND = 0x020329B8 - 0x02000000  # EWRAM offset of the band base in the wram bin
SLOT = 64
ROWS = 16


def slot_rows(bin_path, slot):
    raw = open(bin_path, 'rb').read()
    base = BAND + slot * SLOT
    return [int.from_bytes(raw[base + r * 4:base + r * 4 + 4], 'little') for r in range(ROWS)]


def nibbles(w):
    return [(w >> (4 * k)) & 0xF for k in range(8)]


def report(path):
    print('==', path)
    for slot in (0, 1):
        rows = slot_rows(path, slot)
        nz = [w for w in rows if w]
        distinct = len(set(nz))
        rep = max((nz.count(w) for w in set(nz)), default=0)
        ink = sorted({k for w in nz for k, v in enumerate(nibbles(w)) if v})
        outside = sorted({k for w in nz for k, v in enumerate(nibbles(w)) if v and k > 5})
        print(' slot %d: nonzero %2d distinct %2d maxrep %d ink-nibbles %s out-of-n0-n5 %s'
              % (slot, len(nz), distinct, rep, ink, outside))
        for r, w in enumerate(rows):
            if w:
                print('   row %2d %08X nib %s' % (r, w, nibbles(w)))


for p in sys.argv[1:]:
    report(p)