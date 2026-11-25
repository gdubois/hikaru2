#!/usr/bin/env python3
"""gfx_marquee.py - repaint the name-entry instruction band with English.

The name-entry band (screen y26-41) is seven 32x16 OBJ cells - OAM entries 1-7, tile
names 32+8k, one shared y=26, 32 px apart, cell 0 rightmost. Measured per tile with
`tools/mgba_sweep.py --step 0x20` on `tools/routes/name_entry.txt`, shot 5800:

    chunk k   name   OBJ VRAM   screen x at f5800
        0      32     0x10400        244
        1      40     0x10500        212
      ...       ...       ...         ...
        6      80     0x10A00         52

so one message = 7 chunks of 32x16 px = a 224x16 canvas stored RIGHT-to-LEFT (chunk 6
is the leftmost 32 px). Tiles inside a chunk are row-major: 4 tiles left-to-right, then
the same 4 for the lower half; 4bpp chunky, low nibble = left pixel, index 0 transparent.

The container is the HG\x05 record at 0x4FD52C: header 0x10 + 8*14 chunk entries, payload
0x4FD5AC, 0xE00 bytes: chunk k copies verbatim to OBJ VRAM 0x10400 + 0x100*k (names 32+8k;
header word 4 = 0x0400 is that destination, word 5 = 0xE00 the length, as in the
bubble/bar-word records). Verified against a VRAM dump at f5800 of the JP ROM.

    chunks 0-6   blue   「名前を入力し、決定ボタンを押してください」  ink ramp 1..7
    chunks 7-13  yellow 「名前が入力されていません」                  ink ramp 9..15

Both use OBJ palette 5. Message A's JP stroke body is index 1; the warning's body is the ramp
9-14 ringed by an outline of 15 (measured at f8400: 1180 of 2768 ink pixels are index 15), so
the English capitals take the body's brightest index flat - 1 for A, 9 for B - like every other
painted label; index 15 would render the warning in JP's outline colour (orange) instead of
yellow. Both messages are reachable: A on `tools/routes/name_entry.txt`, B once the name field
is emptied (B three times) and OK is pressed - `tools/routes/name_warn.txt`, where B is resident
in the slot from f7700 and the whole sentence is on screen at f8400. The game does not re-point
the slot: it copies the 0x700-byte slice of whichever message is up into 0x10400 (at f8400 slot
j holds chunk 7+j, slots 0-1 being the blank chunks 7-8). Scroll: the seven cells keep their
32 px pitch and slide LEFT ~1 px/frame (measured f5800 x52 -> f6000 x-148); a cell with x >= 240
or x < 0 is simply clipped (the game keeps x in 0..511, so hidden cells report x + 512), and
after the canvas has passed there is a blank gap, then a new pass. The tile names never change
while a message is up, so the strip is painted once, in place.

Byte length is fixed by the copy (a straight 0xE00 load into a fixed VRAM slot) and by
build.py's `assert len(new) == len(old)`: every row replaces its chunk's bytes 1:1.

    python3 tools/gfx_marquee.py ROM --tsv patches/gfx_marquee.tsv
    python3 tools/gfx_marquee.py ROM --scratch work/gfx/p20/scratch_marquee.gba
"""
import argparse
import os
import struct
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "shared", "tools"))
from gfx_font import GLYPHS  # noqa: E402

REC = 0x4FD52C                 # HG\x05 container for the two marquee messages
CELLS = 7                      # OBJ cells (chunks) per message
CHUNK = 0x100                  # one 32x16 chunk: 8 tiles of 4bpp
CANVAS = (224, 16)             # px per message
PAD = 2                        # left margin of the text inside the canvas
# (first chunk of the message, text, ink index in OBJ palette 5)
MSGS = ((0, "ENTER A NAME AND PRESS THE OK BUTTON", 1),
        (7, "NO NAME HAS BEEN ENTERED", 9))
PAY = REC + 0x10 + 8 * CELLS * len(MSGS)   # payload start; payload_of() checks the header


def payload_of(rom):
    """(payload offset, chunk count) of the container at REC, checked against its header."""
    if rom[REC:REC + 4] != b"HG\x05\x00":
        sys.exit("no HG\\x05 record at %#x" % REC)
    n = struct.unpack_from("<H", rom, REC + 0x0C)[0]
    return REC + 0x10 + 8 * n, n


def strip(text, fg):
    """CELLS*CHUNK bytes: `text` in 5x7 capitals on the 224x16 canvas, chunk 0 rightmost."""
    text = text.upper()
    if 6 * len(text) - 1 > CANVAS[0] - PAD:
        sys.exit("text %r too long for the %d px canvas" % (text, CANVAS[0]))
    grid = [[0] * CANVAS[0] for _ in range(CANVAS[1])]
    px = PAD
    for ch in text:
        if ch not in GLYPHS:
            sys.exit("no glyph %r in gfx_font" % ch)
        for row, bits in enumerate(GLYPHS[ch]):
            for col, bit in enumerate(bits):
                if bit == "#":
                    grid[(CANVAS[1] - 7) // 2 + row][px + col] = fg
        px += 6
    out = bytearray(CELLS * CHUNK)
    for cx in range(CANVAS[0]):
        k = CELLS - 1 - cx // 32                      # chunk holding canvas column cx
        for cy in range(CANVAS[1]):
            idx = grid[cy][cx]
            if not idx:
                continue
            p = (k * CHUNK + ((cy // 8) * 4 + (cx % 32) // 8) * 0x20
                 + (cy % 8) * 4 + (cx % 8) // 2)
            out[p] |= idx << (4 if cx % 2 else 0)     # low nibble = left pixel
    return bytes(out)


def chunks():
    """The 14 new chunk blocks, in chunk order (0..13)."""
    out = []
    for _, text, fg in MSGS:
        block = strip(text, fg)
        out += [block[k * CHUNK:(k + 1) * CHUNK] for k in range(CELLS)]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--tsv", help="write gfx_labels-style rows for the inked chunks")
    ap.add_argument("--scratch", help="write ROM with both messages painted")
    a = ap.parse_args()

    rom = bytearray(open(a.rom, "rb").read())
    pay, n = payload_of(rom)
    if n != CELLS * len(MSGS) or pay != PAY:
        sys.exit("unexpected chunk count %d at %#x" % (n, REC))
    rows = []
    for k, blk in enumerate(chunks()):
        off = pay + CHUNK * k
        old = bytes(rom[off:off + CHUNK])
        if old != blk:                    # 2 canvas columns are blank in JP and EN alike
            rows.append("%d\t%s\t%s" % (off, old.hex(), blk.hex()))
        rom[off:off + CHUNK] = blk
    if a.tsv:
        os.makedirs(os.path.dirname(a.tsv) or ".", exist_ok=True)
        with open(a.tsv, "w", encoding="utf-8") as f:
            f.write("# rom_offset\told_hex\tnew_hex - name-entry marquee chunks, "
                    "5x7 capitals (tools/gfx_marquee.py)\n")
            f.write("\n".join(rows) + "\n")
        print("wrote %s (%d rows)" % (a.tsv, len(rows)))
    if a.scratch:
        os.makedirs(os.path.dirname(a.scratch) or ".", exist_ok=True)
        open(a.scratch, "wb").write(rom)
        print("wrote %s (%s)" % (a.scratch, "; ".join(t for _, t, _ in MSGS)))


if __name__ == "__main__":
    main()
