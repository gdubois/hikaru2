#!/usr/bin/env python3
"""Point a campaign scene's transition card at another card's art pair.

The campaign scene-card table (ROM 0x7D6A88, 17 rows of 0x18) picks the strip card by
record id: u16 HG02 id at +0x00, u16 HG05 id at +0x04 (+0x08 is the shared HG03 plate).
Rewriting those two u16s of one row makes that scene load another card - the only way to
see a not-yet-reachable scene's card on screen (mechanism + frames:
docs/re/cards-990138.md). Never write the shipped cart: --out a scratch ROM under work/.

    python3 -X utf8 tools/force_scene_card.py "rom/Hikaru no Go 2 (Japan).gba" \
        --row 15 --card 5 --out work/gfx/p91/scratch_row.gba
"""
import argparse
import struct

TABLE, STRIDE = 0x7D6A88, 0x18

ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
ap.add_argument("rom", help="cart to read (JP or EN build; the table sits at 0x7D6A88 in both)")
ap.add_argument("--row", type=int, required=True, help="scene/table row to repoint")
ap.add_argument("--card", type=int, required=True, help="table row whose card to load instead")
ap.add_argument("--out", required=True, help="scratch ROM to write")
a = ap.parse_args()

if not (0 <= a.row < 17 and 0 <= a.card < 17):
    raise SystemExit("rows are 0-16")
rom = bytearray(open(a.rom, "rb").read())
dst, src = TABLE + STRIDE * a.row, TABLE + STRIDE * a.card
here, want = struct.unpack_from("<4H", rom, dst), struct.unpack_from("<4H", rom, src)
if (here[0], here[2]) == (want[0], want[2]):
    raise SystemExit(f"row {a.row} already loads row {a.card}'s pair")
print("row %d @%06X: HG02/HG05 %04X/%04X -> %04X/%04X (row %d)"
      % (a.row, dst, here[0], here[2], want[0], want[2], a.card))
struct.pack_into("<H", rom, dst, want[0])
struct.pack_into("<H", rom, dst + 4, want[2])
open(a.out, "wb").write(rom)
print("wrote", a.out)
