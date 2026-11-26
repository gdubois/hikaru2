#!/usr/bin/env python3
"""textins.py - place English replacements into free ROM space and repoint slots.

    python3 -X utf8 tools/textins.py ROM --en text/EN --out SCRATCH

An override file is `text/EN/*.tsv`: `slot<TAB>english` lines (`#` = comment),
`slot` = offset of the 4-byte `0x08000000|ptr` slot in the ROM. Each string is
cp932+NUL, placed together into the largest 0x00 cave (runs_of from
tools/freespace.py; the 0xFB4488 tail always wins), then every slot u32 is
rewritten to the new offset. JP bytes stay where they are, so `textex.py
reassemble` stays byte-exact against the base ROM.
"""
import argparse
import glob
import os
import struct
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
from freespace import runs_of  # noqa: E402


def read_overrides(en):
    """[(slot_offset, english)] from an EN dir (*.tsv) or one .tsv file."""
    paths = [en] if os.path.isfile(en) else sorted(glob.glob(os.path.join(en, "*.tsv")))
    out = []
    for path in paths:
        for line in open(path, encoding="utf-8"):
            if not line.strip() or line.startswith("#"):
                continue
            # keep the value's own spaces: the result-line colour word is `B ` / `W `
            # (a 1-byte fragment swallows the fragment after it, pass 28)
            slot, text = line.rstrip("\r\n").split("\t", 1)
            out.append((int(slot, 0), text))
    return out


def insert(rom, overrides):
    """(new_rom, [(slot, str_off, bytes)]) - place all strings in one 0x00 cave."""
    if not overrides:
        raise SystemExit("no overrides found - check --en path (file or dir)")
    blobs = [(slot, text.encode("cp932") + b"\x00") for slot, text in overrides]
    need = sum(len(b) for _, b in blobs) + len(blobs)  # slack for the pad byte below
    run = max(runs_of(rom, 0x00, need), key=lambda r: r[1])
    rom = bytearray(rom)
    at = run[0]
    placed = []
    for slot, blob in blobs:
        if at & 1:
            at += 1  # the match-result panel printer drops odd-addressed strings (pass 28)
        cur = struct.unpack_from("<I", rom, slot)[0]
        if not 0x08000000 <= cur < 0x09000000:
            raise SystemExit(f"slot 0x{slot:X} holds {cur:08X}, not a 0x08xxxxxx pointer")
        rom[at:at + len(blob)] = blob
        struct.pack_into("<I", rom, slot, 0x08000000 | at)
        placed.append((slot, at, blob))
        at += len(blob)
    return bytes(rom), placed


def main():
    ap = argparse.ArgumentParser(prog="textins.py")
    ap.add_argument("rom")
    ap.add_argument("--en", default=os.path.join(os.path.dirname(TOOLS), "text", "EN"))
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rom = open(a.rom, "rb").read()
    new, placed = insert(rom, read_overrides(a.en))
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    open(a.out, "wb").write(new)
    for slot, off, blob in placed:
        print(f"0x{slot:06X} -> 0x{off:06X} {blob[:-1].decode('cp932')!r}")
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
