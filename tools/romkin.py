#!/usr/bin/env python3
"""romkin.py - how related two GBA dumps are: header, shared 4 KiB blocks, record magics, text shape.

    python3 -X utf8 tools/romkin.py "rom/Hikaru no Go (Japan).gba" "rom/Hikaru no Go 2 (Japan).gba"

Answers the reuse question with bytes, not vibes: identical headers mean the same engine family,
a large shared-block set means whole assets/code blobs were carried over unchanged, HG record
magics mean the graphics-atlas tools transfer, and SJIS-run/pointer-table counts mean the text
pipeline (text2.py) transfers.
"""
import hashlib
import re
import struct
import sys

BLOCK = 4096

def header(rom):
    title = rom[0xA0:0xAC].split(b"\0")[0].decode("latin-1")
    code = rom[0xAC:0xB0].decode("latin-1")
    maker = rom[0xB0:0xB2].decode("latin-1")
    # No header-checksum check: neither dump validates the documented formula (no constant fits
    # both), and AGBoot does not verify it - the byte is not evidence of anything.
    return dict(title=title, code=code, maker=maker, fixed="%02X" % rom[0xB2],
                device="%02X" % rom[0xB4], actual="0x%X" % len(rom))


def blockset(rom):
    return {hashlib.sha1(rom[i:i + BLOCK]).digest() for i in range(0, len(rom) - BLOCK + 1, BLOCK)}


def magics(rom):
    out = {}
    for n in range(0, 8):
        out["HG%02X" % n] = len(re.findall(re.escape(b"HG" + bytes([n])), rom))
    return out


def sjis(rom, minlen=4):
    """Count decoded shift_jis runs (kana/kanji present) and where they live."""
    runs, i, n, first, last = 0, 0, len(rom), None, None
    while i < n:
        start, chars = i, 0
        while i < n:
            b = rom[i]
            if 0x81 <= b <= 0x9F or 0xE0 <= b <= 0xEB:
                t = rom[i + 1] if i + 1 < n else 0
                if 0x40 <= t <= 0x7E or 0x80 <= t <= 0xFC:
                    chars, i = chars + 1, i + 2
                    continue
            break
        if chars >= minlen:
            runs += 1
            first = start if first is None else first
            last = i
        i = max(i, start) + 1
    return dict(runs=runs, span="%s-%s" % (hex(first) if first is not None else "-",
                                           hex(last) if last is not None else "-"))


def pointers(rom):
    """Aligned u32s that look like GBA ROM pointers and land inside SJIS-looking text."""
    total = inside = 0
    for off in range(0, len(rom) - 4, 4):
        v = struct.unpack_from("<I", rom, off)[0]
        if 0x08000000 <= v < 0x08000000 + len(rom):
            total += 1
            t = v - 0x08000000
            b = rom[t] if t < len(rom) else 0
            if 0x81 <= b <= 0x9F or 0xE0 <= b <= 0xEB:
                inside += 1
    return dict(u32=total, into_text=inside)


def main():
    a, b = (open(p, "rb").read() for p in sys.argv[1:3])
    for name, rom in zip(sys.argv[1:3], (a, b)):
        print("%s  sha1 %s" % (name, hashlib.sha1(rom).hexdigest()))
        print("   ", header(rom))
        print("   text", sjis(rom), "pointers", pointers(rom))
        print("    HG magics:", {k: v for k, v in magics(rom).items() if v})
    ba, bb = blockset(a), blockset(b)
    shared = len(ba & bb)
    print("4 KiB blocks: A %d unique, B %d unique, shared %d (%.2f%% of A, %.2f%% of B)"
          % (len(ba), len(bb), shared, 100.0 * shared / len(ba), 100.0 * shared / len(bb)))


if __name__ == "__main__":
    main()
