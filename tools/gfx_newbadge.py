#!/usr/bin/env python3
"""Blank the NEW badge on the freeplay NEW GAME pill.

The badge is a 16x8 OBJ sprite (tiles 0x16b/0x16c) plus an 8x8 cap
(tile 0x16a, OAM 9 flipx, x=78), drawn over the selected entry-screen
button. JP draws "NEW" into it at 5 px pitch; in English the button
label already reads "NEW GAME", so the badge is a duplicated word at
16 px and the vision gate flags it. All other entry buttons carry no
badge: blank every tile to transparent (body 0).

The HG05 pair 0x868A80 is the badge's container and holds a set of
badge tiles per menu (VRAM dumps: campaign 0x16a/0x16b from
0x868B70/0x868B90, champion from 0x868B10/0x868B30, freeplay from
0x868C10/0x868C30). It has no BANDS entry, so this stage is the single
owner; every badge-art tile in 0x868AF0-0x868C50 is blanked (tiles from
0x868C70 on are different art and are left alone).

Usage: python3 tools/gfx_newbadge.py "rom/Hikaru no Go 2 (Japan).gba"
Writes patches/gfx_newbadge.tsv.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools"))

import atlas_codec

TILES = (0x868AF0, 0x868B10, 0x868B30, 0x868B50, 0x868B70, 0x868B90,
         0x868BB0, 0x868BD0, 0x868BF0, 0x868C10, 0x868C30, 0x868C50)


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: gfx_newbadge.py <JP ROM>")
    rom = open(sys.argv[1], "rb").read()
    stored = {off: atlas_codec.enc([[0] * 8 for _ in range(8)]) for off in TILES}
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "patches", "gfx_newbadge.tsv")
    with open(out, "w") as f:
        f.write("# gfx_newbadge: NEW badge tiles (campaign + freeplay sets) blanked\n")
        for off in TILES:
            f.write("%d\t%s\t%s\n" % (off, rom[off:off + 32].hex(), stored[off].hex()))
    print("wrote", out)


if __name__ == "__main__":
    main()
