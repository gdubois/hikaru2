#!/usr/bin/env python3
"""dump_tones.py - run 10 leg-B probe: characterize the 2-tone regions of a
VRAM dump (CPU-side reader output, pass 130) to test the run-9 "second 1-bit
atlas" hypothesis.

For the f1400 distinct-route dump (work/run9/vram_pill.bin) run 9 flagged a
1-bit-tone {0,7}-nibble region at 0xE000-0xE060 / 0xE480 / 0xE4A0 that is
neither verbatim ROM nor a +R remap of the 4-tone pill source - a candidate
"second 1-bit atlas on an unlocated path". {0,7} nibbles are bytes 0x00/0x70,
so the byte-pair to scan for is 0,70.

This probe finds every maximal contiguous run of bytes drawn from a 2-value
set and classifies each:

  stripe/fill      - a p-periodic (p in 2..8) two-tone segment: a dither /
                     decoration fill, NOT glyph art (glyph tiles carry shape,
                     not a short period)
  sparse/background- < 5 % hi density: background dither, not art
  structured       - anything else: inspect by hand (could be glyph art)

Whole-dump scans are noisy (every 4bpp glyph tile is a 2-tone run), so pass
--tones LO,HI (hex bytes) to target the question, e.g. `--tones 0,70`.

Run-10 verdict (docs/re/name-entry-doubling.md §9 add.10, pass-138): the
{0,70} regions are stripe fills and the surrounding span is background dither;
NO 1-bit glyph atlas is resident, and pin 5 (code-driven render, no
surface-class term) + leg A (every name code > 0xFF -> wide path) close the
body leg regardless.
"""
import argparse


def runs_2tone(d, min_len):
    """Yield (start, length, lo, hi) for each maximal run whose bytes are all
    in a 2-value set {lo, hi} (both present) and length >= min_len."""
    n = len(d)
    i = 0
    while i < n:
        a = d[i]          # first value of the run
        b = None          # second value, once one is seen
        j = i + 1
        while j < n:
            v = d[j]
            if v == a or v == b:
                j += 1
            elif b is None:
                b = v     # first distinct second value
                j += 1
            else:
                break     # a third distinct value ends the run
        length = j - i
        if b is not None and length >= min_len:
            lo, hi = sorted((a, b))
            yield (i, length, lo, hi)
            i = j         # skip the whole run; do not re-report it
        elif length >= min_len:
            i = j         # single-value run (uniform background): skip
        else:
            i += 1


def stripe_segment(run, min_len=16, max_period=8):
    """Longest contiguous segment that is p-periodic for some p in
    [2, max_period] AND contains both byte values (a true two-tone stripe,
    not uniform fill). Returns (period, offset, length) or None."""
    L = len(run)
    best = None
    for p in range(2, max_period + 1):
        i = 0
        while i < L:
            j = i + p
            while j < L and run[j] == run[j - p]:
                j += 1
            if j - i >= min_len and len(set(run[i:j])) == 2:
                if best is None or (j - i) > best[2]:
                    best = (p, i, j - i)
            i = j if j > i else i + 1
    return best


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dump", help="VRAM dump bin (CPU-side reader output)")
    ap.add_argument("--min-len", type=int, default=16,
                    help="minimum 2-tone run length to report (default 16)")
    ap.add_argument("--tones", metavar="LO,HI",
                    help="report only this byte-value pair, hex, e.g. 0,70 "
                         "(the run-9 {0,7}-nibble stripe = bytes 0x00/0x70); "
                         "whole-dump scans are noisy because every 4bpp glyph "
                         "tile is a 2-tone run")
    args = ap.parse_args()

    want = None
    if args.tones:
        lo_s, hi_s = args.tones.split(",")
        want = (int(lo_s.strip(), 16), int(hi_s.strip(), 16))

    d = open(args.dump, "rb").read()
    print("dump_tones.py - 2-tone region characterization (run 10, leg B)")
    print("file %s len 0x%X%s" % (args.dump, len(d),
          "" if want is None else " bytes {%02X,%02X}" % want))
    found = 0
    for start, length, lo, hi in runs_2tone(d, args.min_len):
        if want is not None and (lo, hi) != want:
            continue
        run = d[start:start + length]
        density = 100.0 * run.count(hi) / length
        seg = stripe_segment(run)
        if seg is not None:
            p, off, slen = seg
            verdict = "stripe/fill (period %d, %d of %d bytes)" % (p, slen, length)
        elif density < 5.0:
            verdict = "sparse (background/dither-like)"
        else:
            verdict = "structured (inspect by hand)"
        print("  0x%05X len 0x%-5X bytes {%02X,%02X} hi-density %5.1f%% -> %s"
              % (start, length, lo, hi, density, verdict))
        print("        first 16: %s" % run[:16].hex(" "))
        found += 1
    if not found:
        print("  (no matching 2-tone runs >= %d bytes)" % args.min_len)


if __name__ == "__main__":
    main()