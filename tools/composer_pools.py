#!/usr/bin/env python3
"""composer_pools.py - run 10 leg-A probe: dump the name-entry composer's three
mode pools (hiragana / katakana / alnum) and report, per mode, the Shift-JIS code
range the composer can emit and how many of those codes fall in the narrow render
carrier's coverage (codes <= 0xFF -> the w=6 path).

Why this decides expressibility: the printer render pass (0x080411E0-0x080412B2,
run 9 pin 5) is CODE-DRIVEN with no surface-class term -
    code >  0xFF -> wide  path (w=h=12, A094(2) base + 72*bsearch(code))
    code <= 0xFF -> narrow path (w=6, h=12, A094(5) base + 36*code)
The composer (name-entry printer) selects a mode pool from the mode byte at
scene+0x22 (0=hiragana, 1=katakana, 2=alnum) and indexes it; each entry is a
big-endian u16 Shift-JIS code. If EVERY mode emits codes > 0xFF, the narrow
carrier (0x00-0xFF) holds no name-glyph slices and a narrow player name is
inexpressible as an index/advance patch.

Pool ROM addresses (pass-100 / kanaoff history), base JP cart 0x08000000 base:
    hiragana 0x086880B4, katakana 0x08688178, alnum 0x0868823C
Each pool spans 0xC4 = 98 big-endian u16 entries (gap-derived). The alnum tail
runs into the next data structure; the SJIS lead-byte filter (0x81-0x9F) drops
it. Dynamic confirmation of the mode->pool map and the emitted codes is via
tools/shared/tools/ramwp.py on tools/routes/name_entry_distinct.txt (poke the
mode byte at 0x0202A9CA with width=1, dump the name buffer at 0x0202A9AE).

    python3 -X utf8 tools/composer_pools.py "rom/Hikaru no Go 2 (Japan).gba"
"""
import argparse

POOLS = [
    (0, "hiragana", 0x086880B4),
    (1, "katakana", 0x08688178),
    (2, "alnum",    0x0868823C),
]
POOL_ENTRIES = 98            # gap-derived pool span (0xC4 / 2); SJIS filter drops any boundary entry
SJIS_LO, SJIS_HI = 0x81, 0x9F  # lead-byte window for "is a Shift-JIS code"


def decode(code):
    try:
        return code.to_bytes(2, "big").decode("shift_jis")
    except Exception:
        return "?"


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rom", nargs="?", default="rom/Hikaru no Go 2 (Japan).gba",
                    help="base JP cart (.gba)")
    ap.add_argument("--entries", type=int, default=POOL_ENTRIES,
                    help="entries to read per pool (default %(default)d)")
    args = ap.parse_args()

    data = open(args.rom, "rb").read()
    print("Composer pool code ranges - name-entry expressibility (run 10, leg A)")
    print("narrow render carrier covers codes <= 0xFF (w=6 path); wide path > 0xFF.\n")

    narrow_total = 0
    for mode, name, addr in POOLS:
        off = addr - 0x08000000
        codes = []
        for i in range(args.entries):
            o = off + i * 2
            if o + 2 > len(data):
                break
            codes.append((data[o] << 8) | data[o + 1])
        sjis = [c for c in codes if SJIS_LO <= (c >> 8) <= SJIS_HI]
        narrow = [c for c in sjis if c <= 0xFF]
        wide = [c for c in sjis if c > 0xFF]
        lo = min(sjis) if sjis else 0
        hi = max(sjis) if sjis else 0
        narrow_total += len(narrow)
        print("mode=%d %-9s @0x%08X: read %d, SJIS codes %d, range 0x%04X..0x%04X"
              % (mode, name, addr, len(codes), len(sjis), lo, hi))
        print("            codes <= 0xFF (narrow carrier): %d    codes > 0xFF (wide): %d"
              % (len(narrow), len(wide)))
        print("            glyphs: %s ..." % " ".join(decode(c) for c in sjis[:14]))

    print()
    if narrow_total == 0:
        print("VERDICT: every mode emits only codes > 0xFF; the narrow carrier (0x00-0xFF)")
        print("holds NO name-glyph slices -> a narrow name is inexpressible as an")
        print("index/advance patch (pass-138 / docs/re/name-entry-doubling.md §9 add.10).")
    else:
        print("NOTE: %d code(s) <= 0xFF found - re-inspect before concluding." % narrow_total)


if __name__ == "__main__":
    main()