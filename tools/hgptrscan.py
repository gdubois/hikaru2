#!/usr/bin/env python3
"""hgptrscan.py - find tables of u32 pointers that aim at HG container headers.

Game 1 composes link dialogs from a 16-byte-stride table at 0x2CF250 of
`[map][HG04][HG03][0]` (tools/hgmap.py). This dump's twin is unknown, so scan
for it: every 4-aligned u32 whose value (bare 0x08 bus form, flag-masked form,
or raw offset) lands on an `HG<1..6>` header is a slot; a maximal run of
consecutive qualifying slots >= MIN is a table candidate. Output names each
table's stride pattern and the target header types, so a game-1-shaped
[HG01][HG04][HG03][0] quad or an [HG02][HG05] pair-run is visible at a glance.

  python3 -X utf8 tools/hgptrscan.py ROM [--min 2] [--ctx]
"""
import argparse
import re
import struct
import sys

HEAD = re.compile(rb"HG[\x01-\x06]")


def headers(data):
    """offset -> type for every HG magic hit (byte-exact, like romkin counts)."""
    return {m.start(): data[m.start() + 2] for m in HEAD.finditer(data)}


def targets(v, n):
    """ROM-offset candidates for one stored u32 (same three forms as ptrscan)."""
    if 0x08000000 <= v < 0x09000000 and v - 0x08000000 < n:
        yield v - 0x08000000
    if v & 0xF0000000 in (0x80000000, 0x10000000, 0x20000000):
        m = (v & 0x00FFFFFF) + 0x08000000
        if 0x08000000 <= m < 0x09000000 and m - 0x08000000 < n:
            yield m - 0x08000000
    if 0 < v < n:
        yield v


def scan(data, min_run):
    n = len(data)
    hdr = headers(data)
    hits = []
    for slot in range(0, n - 4, 4):
        v = struct.unpack_from("<I", data, slot)[0]
        if not v:
            continue
        for off in targets(v, n):
            if off in hdr:
                hits.append((slot, off, hdr[off]))
                break
    tables, cur = [], []
    for slot, off, t in sorted(hits):
        if cur and slot == cur[-1][0] + 4:
            cur.append((slot, off, t))
        else:
            if len(cur) >= min_run:
                tables.append(cur)
            cur = [(slot, off, t)]
    if len(cur) >= min_run:
        tables.append(cur)
    return hdr, hits, tables


def main():
    ap = argparse.ArgumentParser(prog="hgptrscan", description=__doc__.splitlines()[0])
    ap.add_argument("rom")
    ap.add_argument("--min", type=int, default=2, help="minimum consecutive slots (default 2)")
    ap.add_argument("--ctx", action="store_true", help="print each table's slot->target rows")
    ap.add_argument("--top", type=int, default=0, help="print only the N biggest tables")
    a = ap.parse_args()
    data = open(a.rom, "rb").read()
    hdr, hits, tables = scan(data, a.min)
    print(f"HG headers: {len(hdr)}   pointer slots: {len(hits)}   "
          f"tables (>={a.min} consecutive slots): {len(tables)}")
    tables.sort(key=lambda t: -len(t))
    for t in (tables[:a.top] if a.top else tables):
        types = "".join(str(x[2]) for x in t)
        print(f"0x{t[0][0]:06X}..0x{t[-1][0] + 4:06X}  {len(t):3d} slots  "
              f"targets HG{'-'.join(types[:24])}{'..' if len(types) > 24 else ''}  "
              f"at {t[0][1]:06X}" + (f"-{t[-1][1]:06X}" if len(t) > 1 else ""))
        if a.ctx:
            for slot, off, t_ in t:
                print(f"    slot 0x{slot:06X} -> HG{t_} @ 0x{off:06X}")


if __name__ == "__main__":
    main()
