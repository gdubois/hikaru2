#!/usr/bin/env python3
"""remap_table.py - run 11 STEP 1: the render-time full-width -> ASCII remap table.

The name-entry composer pools (tools/composer_pools.py, pass-100 addresses) emit ONLY
Shift-JIS codes > 0xFF, so every name code takes the printer render pass's WIDE path
(w=h=12, A094(2) base + 72*bsearch(code)) - the pill/field shows full-width wide art.

USER RULING (2026-12-14): remap the NAME surface's code16 stream at render time. For each
composer-pool code, decode cp932 (Shift-JIS), NFKC-normalize; when the result is a SINGLE
character in 0x20..0x7E (full-width latin / digit / symbol), map the SJIS code to that ASCII
code. The render pass is code-driven with no surface-class term (pass-137 pin 5): a code
<= 0xFF naturally takes the NARROW path (w=6, h=12, A094(5) base + 36*code) into the body
narrow font. Kana (hiragana/katakana pools) and any unmappable code get NO entry and stay
wide (accepted residual). The save file keeps full-width codes; the remap is render-only.

This tool prints the code -> ASCII map (the table the render hook will consume) and the
derivation (per-pool, per-code SJIS -> NFKC -> ASCII-or-skip). It is the committed probe.

    python3 -X utf8 tools/remap_table.py ["rom/Hikaru no Go 2 (Japan).gba"] [--entries N]
"""
import argparse
import unicodedata

# Same pool geometry as tools/composer_pools.py (pass-100 addresses, base JP cart).
POOLS = [
    (0, "hiragana", 0x086880B4),
    (1, "katakana", 0x08688178),
    (2, "alnum",    0x0868823C),
]
POOL_ENTRIES = 98
SJIS_LO, SJIS_HI = 0x81, 0x9F  # lead-byte window for "is a Shift-JIS code"
BASE = 0x08000000


def decode(code):
    try:
        return code.to_bytes(2, "big").decode("shift_jis")
    except Exception:
        return None


def remap_one(code):
    """Return ASCII int if code NFKC-normalizes to a single char in 0x20..0x7E, else None."""
    s = decode(code)
    if s is None or len(s) != 1:
        return None
    nf = unicodedata.normalize("NFKC", s)
    if len(nf) != 1:
        return None
    o = ord(nf)
    return o if 0x20 <= o <= 0x7E else None


def read_pool(data, addr, entries):
    off = addr - BASE
    codes = []
    for i in range(entries):
        o = off + i * 2
        if o + 2 > len(data):
            break
        codes.append((data[o] << 8) | data[o + 1])
    return [c for c in codes if SJIS_LO <= (c >> 8) <= SJIS_HI]


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rom", nargs="?", default="rom/Hikaru no Go 2 (Japan).gba")
    ap.add_argument("--entries", type=int, default=POOL_ENTRIES)
    args = ap.parse_args()

    data = open(args.rom, "rb").read()
    print("Render-time remap table - full-width SJIS -> ASCII (run 11, STEP 1)")
    print("rule: cp932 decode -> NFKC -> single char in 0x20..0x7E maps; else NO entry.\n")

    table = {}          # sjis code -> ascii code
    per_pool = {}
    for mode, name, addr in POOLS:
        sjis = read_pool(data, addr, args.entries)
        mapped, skipped = [], []
        for c in sjis:
            a = remap_one(c)
            if a is None:
                skipped.append(c)
            else:
                mapped.append((c, a))
                # A code can appear in more than one pool; first wins (pools are disjoint
                # by construction but keep it deterministic).
                table.setdefault(c, a)
        per_pool[name] = (sjis, mapped, skipped)
        print("mode=%d %-9s @0x%08X: %d SJIS codes, %d map to ASCII, %d stay (kana/unmappable)"
              % (mode, name, addr, len(sjis), len(mapped), len(skipped)))

    print("\n=== code -> ASCII map (%d entries) ===" % len(table))
    for c in sorted(table):
        print("  0x%04X  %r  ->  0x%02X  %r"
              % (c, decode(c), table[c], chr(table[c])))

    print("\n=== unmapped codes (stay wide; kana + no-NFKC-ASCII) ===")
    for name in ("hiragana", "katakana", "alnum"):
        sjis, mapped, skipped = per_pool[name]
        if skipped:
            sample = " ".join("%s(0x%04X)" % (decode(c) or "?", c) for c in skipped[:20])
            print("  %-9s: %d stay -> %s%s"
                  % (name, len(skipped), sample, " ..." if len(skipped) > 20 else ""))

    print("\nVERDICT: %d of the composer codes remap to ASCII (narrow render path);"
          % len(table))
    print("         the rest (kana) stay wide - accepted residual per user ruling.")


if __name__ == "__main__":
    main()
