#!/usr/bin/env python3
"""narrow_carrier_probe.py - run 11 STEP 3: is the printer's NARROW glyph carrier real?

The render pass (pass-137 pin 5) is code-driven with no surface-class term:
    code >  0xFF -> WIDE   (w=h=12, A094(2) carrier, 72*bsearch(code) slice)
    code <= 0xFF -> NARROW (w=6,  h=12, A094(5) carrier, 36*code slice)
A094(arg) = base + desc[arg]  where base = *(0x0201D9B4) (EWRAM) and
desc[i] = *(base + i*4) (ROM, located at base).

The user-chosen render-time remap maps the name surface's full-width latin/digit/symbol
codes to ASCII (<= 0xFF) so they take the NARROW path into the "body narrow font".
This probe resolves the open question: does the NARROW carrier actually hold glyph
slices for ASCII codes, or is it unused/filler? It reads the base pointer from an mGBA
EWRAM dump, walks the descriptor, and renders the narrow slices for example codes as
binary masks (each glyph = 6x12 px, 4bpp = 36 B; '#' = ink, '.' = blank).

    python3 -X utf8 tools/narrow_carrier_probe.py ROM --wram EWRAM_DUMP [--codes 41,61,...]
"""
import argparse
import struct

B = 0x08000000
BASE_PTR_OFF = 0x0201D9B4 - 0x02000000   # EWRAM/wram-region offset of the carrier base ptr


def mask_lines(rom, addr, w_bytes, h):
    sl = rom[addr - B:addr - B + w_bytes * h]
    out = []
    for r in range(h):
        row = sl[r * w_bytes:(r + 1) * w_bytes]
        m = ""
        for byte in row:
            m += ("#" if byte >> 4 else ".") + ("#" if byte & 0xF else ".")
        out.append("      " + m)
    return out


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rom")
    ap.add_argument("--wram", help="EWRAM dump (mgba_run --ramdump N:wram=...) for the base ptr")
    ap.add_argument("--base", type=lambda x: int(x, 0), help="override base pointer (CPU addr)")
    ap.add_argument("--codes", default="41,57,61,77,30,20,2E",
                    help="comma-sep hex codes to render (default A W a w 0 <sp> .)")
    a = ap.parse_args()
    rom = open(a.rom, "rb").read()
    if a.base is not None:
        base = a.base
    else:
        base = struct.unpack_from("<I", open(a.wram, "rb").read(), BASE_PTR_OFF)[0]
    desc = [struct.unpack_from("<I", rom, base - B + 4 * i)[0] for i in range(8)]
    print("base ptr   %08X" % base)
    print("desc[0..7] " + " ".join("%08X" % d for d in desc))
    wide, narrow = base + desc[2], base + desc[5]
    print("wide   carrier %08X (file %07X)" % (wide, wide - B))
    print("narrow carrier %08X (file %07X)" % (narrow, narrow - B))

    def dens(addr, n):
        r = rom[addr - B:addr - B + n]
        return sum(1 for b in r if b), len(r)

    wn, wt = dens(wide, 0x4000)
    nn, nt = dens(narrow, 256 * 36)
    print("wide   region nonzero bytes %6d/%d (%4.1f%%)" % (wn, wt, 100.0 * wn / wt))
    print("narrow region nonzero bytes %6d/%d (%4.1f%%)" % (nn, nt, 100.0 * nn / nt))

    for code in [int(x, 16) for x in a.codes.split(",")]:
        ch = chr(code) if 32 <= code < 127 else "?"
        print("\ncode %02X '%s'  narrow slice @ %08X:" % (code, ch, narrow + 36 * code))
        for ln in mask_lines(rom, narrow + 36 * code, 3, 12):
            print(ln)


if __name__ == "__main__":
    main()