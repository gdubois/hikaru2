#!/usr/bin/env python3
"""mgba_sav.py - patch an SRAM save file so a cold run starts from chosen stats.

  python3 tools/mgba_sav.py BASE.sav --set ADDR:VAL [-w 2] [--out OUT.sav]

BASE.sav is a save written by `tools/mgba_run.py --sav FILE` (raw SRAM, 32767 B for
this ROM). ADDR is a byte offset in that file; VAL is decimal/hex. -w picks the field
width (1/2/4, default 2 = little-endian u16). Multiple --set flags are applied in order.
The file keeps its size; offsets past the end are an error.

The save layout (read off the loader at ROM 0x264, which is what rejects hand-patched
saves): 0x0000 "ABBACKUP" magic; 0x0104..0x1FF a checksum table, one byte per 0x80-byte
data block, block k at 0x0200+0x80*k holding `sum(block bytes) & 0xFF`; then the blocks.
Blocks used by this ROM: 0x0200 (settings), 0x0280 (player stats), 0x1080 (game-record
list), 0x1600 (kifu body), 0x6880/0x6900 (profile/name), 0x6C00/0x6C80 (last match).
Every --set is followed by a full recompute of the table, so a patched block still
passes the load-time check. Writing table bytes by hand is pointless - they get fixed.
The old note here called 0x00121 "rank points": it is the table entry for the block at
0x1080, i.e. a checksum, not a stat (pass 50's misread).
"""
import argparse
import os
import sys

BLOCKS = 0xFC          # table entries 0x104..0x1FF; blocks 0xFC..0xFF would land in block 0


def recompute_checksums(buf):
    """Rewrite the save's checksum table: buf[0x104+k] = sum(block k) & 0xFF."""
    fixed = 0
    # shortcut: a dump shorter than the table just covers fewer blocks (tests use tiny buffers)
    for k in range(min(BLOCKS, (len(buf) - 0x200) // 0x80 + 1)):
        want = sum(buf[0x200 + 0x80 * k: 0x280 + 0x80 * k]) & 0xFF
        if buf[0x104 + k] != want:
            buf[0x104 + k] = want
            fixed += 1
    return fixed


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("base", help="save file to read (raw SRAM)")
    ap.add_argument("--set", action="append", default=[], metavar="ADDR:VAL",
                    help="byte offset:value to write (repeatable)")
    ap.add_argument("-w", "--width", type=int, default=2, choices=(1, 2, 4),
                    help="field width in bytes (default 2)")
    ap.add_argument("--out", help="output path (default: overwrite BASE)")
    a = ap.parse_args(argv)

    buf = bytearray(open(a.base, "rb").read())
    for spec in a.set:
        off, val = spec.rsplit(":", 1)
        off, val = int(off, 0), int(val, 0)
        if not 0 <= off <= len(buf) - a.width:
            sys.exit(f"{spec}: offset+width past end of save ({len(buf)} B)")
        before = int.from_bytes(buf[off:off + a.width], "little")
        buf[off:off + a.width] = val.to_bytes(a.width, "little")
        print(f"set {off:#07x}: {before} -> {val} ({a.width} B)")
    fixed = recompute_checksums(buf)
    if fixed:
        print(f"recomputed {fixed} block checksum(s) at 0x104+k")
    out = a.out or a.base
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    open(out, "wb").write(buf)
    print(f"{out}: {len(buf)} B")


if __name__ == "__main__":
    main(sys.argv[1:])
