#!/usr/bin/env python3
"""Flag-dependence census over the pill-stager narrow-leg region (pass 210, 4th
bounded mechanism test).

Disassembles a row-loop region on a ROM (default 0x08042B48-0x08042C0E, the
0x08042C06 stager), then:

  1. split-half check: verify no 32-bit (4-byte) Thumb instruction spans any byte
     of the pack region (default 0x08042B98-0x08042BB3), so a same-size 16-bit
     halfword substitution cannot desync the instruction stream;
  2. list every flag WRITER inside the pack region;
  3. list every flag CONSUMER (bxx / IT entry; cbz/cbnz excluded per the ruling)
     between the pack region and the composite store pair;
  4. for each consumer, walk backwards to the nearest preceding flag write and
     report whether a pack-region flag survives to it or an intervening write
     (e.g. the `cmp r1,#0` at the merge point) overwrites it first.

A pack-region flag is LIVE at a consumer only if no flag write occurs between
the pack region's last write and that consumer. If every consumer has an
intervening write, the flag-dependence hypothesis is falsified statically.

    python3 -X utf8 tools/pill_flag_census.py ROM [--lo 0x42B48] [--hi 0x42C0E]
        [--pack-lo 0x42B98] [--pack-hi 0x42BB3] [--store 0x42C06]
"""
import argparse
import re
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_OPT_DETAIL

# Thumb-16 mnemonics that write the APSR flags. Conservative: the "s"-suffix
# data-processing ops plus cmp/cmn/tst. Shift-by-immediate (lsls/lsrs/asrs) are
# included; whether they set N/Z/C does not change the conclusion below because
# the verdict rests on the intervening-write walk, not on the exact flag set.
FLAG_WRITERS = {
    "movs", "cmps", "adds", "subs", "lsls", "lsrs", "asrs",
    "orrs", "ands", "eors", "bics", "mvns", "teq",
    "cmp", "cmn", "tst",
    "adc", "adcs", "sbc", "sbcs", "rors",
}
# conditional-branch mnemonics (flag consumers). cbz/cbnz excluded per ruling.
COND_RE = re.compile(r"^b(eq|ne|hi|lo|cs|cc|mi|pl|vs|vc|ge|lt|gt|le|al|hs)$")


def classify(ins):
    m = ins.mnemonic
    if m == "it":
        return "consumer"
    if m in ("cbz", "cbnz"):
        return "other"  # excluded by the ruling
    if COND_RE.match(m):
        return "consumer"
    if m in FLAG_WRITERS:
        return "writer"
    return "other"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--lo", type=lambda x: int(x, 0), default=0x42B48)
    ap.add_argument("--hi", type=lambda x: int(x, 0), default=0x42C0E)
    ap.add_argument("--pack-lo", type=lambda x: int(x, 0), default=0x42B98)
    ap.add_argument("--pack-hi", type=lambda x: int(x, 0), default=0x42BB3)
    ap.add_argument("--store", type=lambda x: int(x, 0), default=0x42C06)
    a = ap.parse_args()

    rom = open(a.rom, "rb").read()
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    md.detail = True

    # Disassemble a bit before --lo so we can catch any instruction that starts
    # before --lo and spans into the region.
    base = a.lo - 8
    base &= ~1  # Thumb disasm wants an even (halfword-aligned) start
    insns = list(md.disasm(rom[base:a.hi + 8], base))

    print(f"ROM={a.rom}  region 0x{a.lo:06X}-0x{a.hi:06X}  "
          f"pack 0x{a.pack_lo:06X}-0x{a.pack_hi:06X}  store=0x{a.store:06X}")
    print(f"decoded {len(insns)} instructions from 0x{base:06X}")

    # --- 1. split-half check over the pack region -------------------------
    span_bad = []
    for ins in insns:
        if ins.address + 2 > a.pack_lo and ins.address < a.pack_hi:
            if ins.size != 2:
                span_bad.append(ins)
    print("\n[1] split-half check (pack region 0x%X-0x%X):" % (a.pack_lo, a.pack_hi))
    if span_bad:
        for ins in span_bad:
            print(f"  SPAN-HAZARD 0x{ins.address:06X}: {ins.bytes.hex(' ')} "
                  f"{ins.mnemonic} {ins.op_str} (size {ins.size})")
    else:
        print("  OK: every instruction overlapping the pack region is 16-bit; "
              "no 32-bit instruction spans any pack-region byte")

    # --- index instructions by address ------------------------------------
    by_addr = {ins.address: ins for ins in insns}
    addrs = sorted(by_addr)

    # --- 2. flag writers inside the pack region ---------------------------
    print("\n[2] flag WRITERS inside the pack region:")
    pack_writers = []
    for ad in addrs:
        if a.pack_lo <= ad < a.pack_hi:
            ins = by_addr[ad]
            c = classify(ins)
            if c == "writer":
                pack_writers.append(ad)
                print(f"  0x{ad:06X}: {ins.bytes.hex(' '):<10} {ins.mnemonic} "
                      f"{ins.op_str}")
    if not pack_writers:
        print("  (none)")

    # --- 3+4. consumers between pack region and store, with nearest writer -
    print("\n[3/4] flag CONSUMERS in (0x%X, 0x%X] and nearest preceding flag write:"
          % (a.pack_hi, a.store))
    last_writer = None
    live = 0
    for ins in insns:
        ad = ins.address
        if ad <= a.pack_hi:
            # track the last flag write up to the pack-region boundary
            if classify(ins) == "writer" and ad < a.pack_hi:
                last_writer = ad
            continue
        if ad > a.store:
            break
        c = classify(ins)
        if c == "consumer":
            survives = (last_writer is not None and last_writer >= a.pack_lo
                        and last_writer < a.pack_hi)
            tag = "LIVE(pack-region flag)" if survives else \
                  ("overwritten by 0x%06X" % last_writer if last_writer else "no prior write")
            print(f"  0x{ad:06X}: {ins.bytes.hex(' '):<10} {ins.mnemonic} "
                  f"{ins.op_str:<22} <- {tag}")
            if survives:
                live += 1
        elif c == "writer":
            last_writer = ad
    print(f"\nVERDICT: {live} consumer(s) read a live pack-region flag; "
          + ("flag-dependence PLAUSIBLE" if live else
             "every consumer's flags come from an intervening write -> "
             "pack-region flags are DEAD (hypothesis falsified statically)"))


if __name__ == "__main__":
    main()