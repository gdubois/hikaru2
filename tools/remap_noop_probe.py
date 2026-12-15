#!/usr/bin/env python3
"""remap_noop_probe.py - run-11bis: build a no-op control from a patched scratch ROM.

Copies the patched scratch and zeroes the 772-entry remap table (cave+0x100) while
keeping the hook + trampoline in place, so the remap loop never writes. Used to
bisect whether the producer-queue trampoline perturbs the name-entry UI independent
of the remap value (pass-139 STEP 3 "Run-11bis bisect").

    python3 -X utf8 tools/remap_noop_probe.py work/nameremap/scratch.gba \
        -o work/nameremap/scratch_noop.gba [--cave 0x0ff26c8]
"""
import argparse
import sys

TABLE_OFF = 0x100          # table sits at cave+0x100 (name_remap_patch.TABLE_OFF_IN_CAVE)
TABLE_BYTES = 0x608        # 772 entries * 2


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("rom")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--cave", type=lambda x: int(x, 0), default=0x0FF26C8)
    a = ap.parse_args()

    data = bytearray(open(a.rom, "rb").read())
    tbl = a.cave + TABLE_OFF
    data[tbl:tbl + TABLE_BYTES] = b"\x00" * TABLE_BYTES
    open(a.out, "wb").write(bytes(data))
    print("wrote %s (table zeroed at %#x)" % (a.out, tbl))
    return 0


if __name__ == "__main__":
    sys.exit(main())