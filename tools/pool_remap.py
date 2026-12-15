#!/usr/bin/env python3
"""pool_remap.py - run 16 STEP 1: decision D's re-site as a DATA patch.

Run 15 proved the pill band is staged ON DIRTY by fn1 0x4293C + writer 0x42BE0 and
that the measure/render printer windows are a DIFFERENT instance (remap there = pill
no-op). Run 16 STEP 0 pins the real name chain:

  composer caller 0x08036F80 (mode dispatch on scene+0x22; per-mode pool base load,
    single literal ref per pool at 0x36FB4/0x36FE0/0x3707C) -> entry pointer
    r1 = pool_base + idx*2 -> bl byte-copy helper 0x00A464 (strb loop) copies the
    pool entry's TWO BYTES verbatim into the input slot 0x0202A9AE + 2*counter
    (watch: write pc 0x00A46C lr 0x037009 at f1160, first press);
  producer 0x40E90-0x40FB8 reads the slot bytes (ldrb [r4] at 0x40EBC / 0x40EFA /
    0x40FB0 + class predicate 0x43280) and fills the {code16,x8,y8} queue at
    printer+4 = 0x0202FFB8 (strh 0x40FB8, f1161+ per press);
  the measure window 0x40D00-0x40D90 READS the queue per press (0x40D12/0x40D32,
    lr 0x42E93) - run 15's "queue unread" was a broken --from arming artifact.

The pools have EXACTLY ONE reader each (the single literal ref inside the composer
caller; ROM-wide scan for the LE u32 pool addresses finds 1 hit per pool), so
patching the pool entry bytes is NAME-SCOPED BY CONSTRUCTION - no code patch, no
hook, no scope runtime risk beyond the composer itself.

The copy is verbatim pool-byte0 -> slot+0, pool-byte1 -> slot+1, and every consumer
reads the slot as an LE u16 code (producer ldrh/ldrb pair, save write, rank record).
A mapped code C -> ASCII A therefore becomes: pool entry bytes := (A & 0xFF, 0x00),
so the slot receives LE u16 = A (<= 0xFF -> the printer/producer NARROW leg, w=6,
body font). Kana and unmappable codes keep their SJIS bytes (wide residual, per
user ruling). Save files written after the patch hold narrow codes; old saves keep
full-width codes and render wide (inferred residual, not reachable pre-patch).

    python3 -X utf8 tools/pool_remap.py [--rom ROM] [--out OUT] [--dry]
"""
import argparse
import sys

sys.path.insert(0, "tools")
from remap_table import POOLS, POOL_ENTRIES, BASE, remap_one  # noqa: E402

ROM = "rom/Hikaru no Go 2 (Japan).gba"
OUT = "work/nameremap/scratch_r16.gba"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", default=ROM)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()

    data = bytearray(open(a.rom, "rb").read())
    total = 0
    patches = []
    for mode, name, addr in POOLS:
        foff = addr - BASE
        mapped = 0
        for idx in range(POOL_ENTRIES):
            code = int.from_bytes(data[foff + idx * 2: foff + idx * 2 + 2], "big")
            ascii_code = remap_one(code)
            if ascii_code is None:
                continue
            data[foff + idx * 2] = ascii_code & 0xFF
            data[foff + idx * 2 + 1] = 0x00
            patches.append((foff + idx * 2, ascii_code))
            mapped += 1
            if mapped <= 4:
                print("  %s[%02d] SJIS 0x%04X -> slot bytes %02X 00 (LE u16 0x%04X)"
                      % (name, idx, code, ascii_code, ascii_code))
        print("%s pool @0x%08X: %d/%d entries remapped" % (name, addr, mapped, POOL_ENTRIES))
        total += mapped
    print("total mapped entries: %d" % total)
    if a.dry:
        print("dry run: no file written")
        return
    with open(a.out, "wb") as fh:
        fh.write(data)
    # verify: re-read; every patched entry must now read as LE u16 = the ascii code
    back = open(a.out, "rb").read()
    bad = 0
    for foff, ascii_code in patches:
        le = int.from_bytes(back[foff:foff + 2], "little")
        if le != ascii_code:
            bad += 1
    print("verify: %d/%d patched entries read back as LE u16 ascii (must be 0 bad)"
          % (bad, len(patches)))
    print("wrote %s (%d bytes)" % (a.out, len(back)))


if __name__ == "__main__":
    main()