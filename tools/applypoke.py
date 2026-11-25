#!/usr/bin/env python3
"""applypoke.py ROM POKE.TSV OUT - byte pokes from "<off> <oldhex> <newhex>" lines; asserts the
old bytes match so a stale poke can never silently apply. Scratch lookers only (repointing the
link box-script entry operand at 0x2CF59C to draw a dialog no solo route reaches - passes 61/63);
a poked ROM is never shipped and never written into build/."""
import sys

rom = bytearray(open(sys.argv[1], "rb").read())
for ln in open(sys.argv[2]):
    if ln.startswith("#") or not ln.strip():
        continue
    off, old, new = ln.split()
    o = int(off, 16)
    n = len(old) // 2
    assert rom[o:o + n].hex() == old, (off, rom[o:o + n].hex())
    rom[o:o + n] = bytes.fromhex(new)
open(sys.argv[3], "wb").write(rom)
