#!/usr/bin/env python3
"""Which ROM byte-form of a block actually reaches VRAM?

Prints, for every ROM block candidate, each encoding tried and where (if
anywhere) the converted bytes appear in a VRAM dump. Used to pin the tile codec
of screen art when the ROM bytes never match VRAM verbatim.

    python3 tools/vramcodec.py work/qa/codec/vram6300.bin \\
        "rom/Hikaru no Go (Japan).gba" 0x3E4B34:64 0x3E4FB4:64
"""
import sys

sys.path.insert(0, "tools")
from gbagfx import decode, encode  # noqa: E402


TSZ = {"gba": 32, "gba8": 64, "chunky": 32}


def forms(blob):
    """candidate VRAM byte forms of a ROM block, tile by tile."""
    out = {"verbatim": blob}
    for src, dst in [(a, b) for a in TSZ for b in TSZ]:
        try:
            out[f"{src}->{dst}"] = b"".join(
                encode(dst, decode(src, blob[i:i + TSZ[src]]))
                for i in range(0, len(blob), TSZ[src]))
        except ValueError:
            pass
    return out


def main():
    vram = open(sys.argv[1], "rb").read()
    rom = open(sys.argv[2], "rb").read()
    for spec in sys.argv[3:]:
        off, size = (int(x, 0) for x in spec.split(":"))
        size = size or 32
        print(f"== ROM {off:06X} len {size}")
        for name, blob in forms(rom[off:off + size]).items():
            at = vram.find(blob)
            print(f"   {name:14s} {'VRAM +' + hex(at) if at >= 0 else 'no match'}")


main()
