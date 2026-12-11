#!/usr/bin/env python3
"""gfx_hg04plate.py - repaint the words baked into an HG01 map + HG04 atlas BG plate.

Pass 15/19 painted the HG02+HG05 OBJ label runs; the screens' *title banners* and the
rank-records right panel are a different family: an HG01 BG map with its adjacent HG04
atlas (docs/re/graphics.md §Container families / survey table), where the Japanese word is
part of the tile art itself. Attribution recipe per screen: `mgba_run.py --probe F --dump
vramfull/palette`, then `tools/gfx_atlaslive.py VRAM.BIN ROM LO HI` (which HG04 records the
frame actually shows) and `tools/hgbank.py ROM MAP --pal PAL --out DIR` to read the plate.

Painting is the same contract as gfx_hg05plate, on tiles instead of OBJ runs:

  compose the plate (map cells -> atlas blocks, flips applied, chunky 4bpp via atlas_codec
  or raw 8bpp) -> inside each declared word box, blank every pixel that is not the box's
  declared plate index -> typeset the English word centred in the box -> re-encode the cells.

The swap is in-place and same-size (a block's bytes are rewritten, never repointed), and a
block referenced by more than one map cell must come out identical from every one of them,
so shared art cannot be half-painted (the tool raises instead).
Palette-safe by construction: the only indices written are the box's declared plate index and
the Japanese word's own ink / outline indices, so no new colour can appear.
The painting logic itself (typeset rules, ink selection, validation, stage writing) is the
shared `tools/shared/tools/plate_core.py` (pass 37, shared package pass 42); this tool
owns only the HG01+HG04 carrier and SPEC.

Fonts are the house caps (`gfx_font`), tried scale 2 then scale 1, widest font first
(GLYPHS -> FONT4 -> FONT3): the banners take GLYPHS at 2x (the JP title is ~19 px tall),
the rank-records panel takes FONT4 at 1x (a 12 px band, 72 px wide).

    python3 tools/gfx_hg04plate.py ROM --map 0x9AF9D4 --out SCRATCH.GBA --tsv STAGE.tsv
    python3 tools/gfx_hg04plate.py ROM --map 0x9AF9D4 --map 0xEDDF98 --preview PNG
"""
from __future__ import annotations

import argparse
import os
import re
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools"))
import atlas_codec
import gfx_font
import plate_core

# One entry per word: (English word, box x0, y0, x1, y1 in plate px, body, fill, edge).
# The box is the measured Japanese ink band, widened to the plate's straight run and kept
# clear of the plate trim, the end orbs and the panel border. `body` is the plate's own
# background index inside that box; `fill` / `edge` are the Japanese word's ink and outline
# indices (the banners' JP fills are dithered multi-index art, so those plates take the JP
# outline colour flat - `edge` == `fill`).
SPEC = {
    # mode-entry title banners (176x32 / 176x24 plates, 4bpp atlas)
    0x9AF9D4: [("Campaign", 23, 3, 153, 20, 11, 1, 1)],     # champion route: キャンペーンモード
    0x866C6C: [("Free game", 33, 2, 145, 21, 15, 3, 3)],    # freeplay route: フリー対局モード
    0xE8F8FC: [("Survival", 33, 2, 145, 21, 15, 3, 3)],     # server route: サーバイバルモード
    # options screen banner (176x24 plate, 8bpp atlas; the survey's EE11B8+EE124C row)
    0xEE11B8: [("Options", 33, 2, 145, 21, 110, 97, 97)],   # オプション
    # rank-records right panel (80x128, 8bpp atlas): the three beige label bands. The fourth
    # word on the panel, RANK, is already English in the shipped art.
    0xEDDF98: [("Total", 3, 30, 47, 42, 84, 67, 72),        # 通算成績 (g1: 通算成績 = Total)
               ("Campaign", 3, 67, 76, 79, 84, 67, 72),     # キャンペーン達成度
               ("Problem", 3, 92, 56, 104, 84, 67, 72)],   # 問題達成度 (x1 keeps the panel's
                                                           # repeated beige block untouched)
    # pass 33 - the two mode corner tags (240x16 strips). Each strip's map gives the JP word
    # a run of unique atlas blocks and one shared blank block for every cell after it, so the
    # English word must stay inside that run: 80 px here (cells 0-9), 56 px for SURVIVAL
    # (cells 1-7 - cell 0 rides the strip's shared body block). STONE COLLECTION (95 px at
    # 1x, 126 at 2x) never fits, so the tag reads COLLECTION like the management submenu bar
    # (pass 19's ruling for the same 碁石コレクション phrase).
    0xEAE528: [("Collection", 0, 0, 80, 16, 12, 1, 1)],
    0xE8CDF0: [("Survival", 8, 2, 64, 14, 12, 1, 1)],
    # pass 33 - the survival ladder's section banners (176x24 plates, the family whose
    # サーバイバルモード sibling is 0xE8F8FC above): the course-select banner plus the four
    # course banners. Each plate's atlas reuses a few blocks (trim / orb art), so a word may
    # only cover a run of cells whose blocks are its own - measured per plate below. That is
    # why the banners with 72 px of clear plate read just HARD and EXTRA (the JP says
    # HARDコース / EXTRAコース) and the select banner reads COURSES over its three pills;
    # all five land on the house 2x GLYPHS caps the shipped SURVIVAL / CAMPAIGN / FREE GAME
    # banners already use.
    0xE8D088: [("Courses", 40, 8, 128, 24, 15, 3, 3, (24, 0, 152, 24))],
    0xE8D82C: [("Easy", 40, 0, 136, 24, 15, 3, 3, (24, 0, 152, 24))],
    0xE8F098: [("Extra", 40, 0, 112, 24, 15, 3, 3, (24, 0, 152, 24))],
    # pass 35 - the collection stone browser's right panel (104x128 plate, 8bpp atlas):
    # 装備中 sits as navy ink on the panel's white tab strip (box body 1, fill 14 - the
    # word repaint keeps the strip white and just replaces the ink). Block budget
    # (pass-33 rule): the 12 glyph cells own their atlas blocks, but every strip cell from
    # x40 on rides the body block shared with 70 other cells, and the rounded trim owns
    # x0-7 - so the word may only cover x8-40 (32 px, 1x house caps: EQUIPPED's 47 px
    # never fits), and the tab noun loses its suffix like the pass-33 banners. The same
    # plate backs the effect editor's panel, where the tab is identical. 対局用 / the
    # set-title row ride over it as OBJ (gfx_hg05plate BANDS, pass 35).
    0xEC6E20: [("Equip", 8, 22, 40, 34, 1, 14, 4)],
    # pass 59 - the free-play setup chain's title bars: the same yellow-bar plate family as the
    # shipped 0x866C6C banner (body 15 = the bar's yellow, ink 3 = its black word), one 176x24
    # plate per screen. Block budget is live-probed and table-checked: the bars own atlas blocks
    # across x20-156, 0xEDC908 cell 0 rides a body block shared by 48 cells (so RECORDS starts at
    # x8), and 0x866588 stops owning blocks at x127 - see its own note below.
    0x83CEE8: [("Character select", 20, 3, 156, 21, 15, 3, 3)],  # opponent select キャラクター選択
    # GAME MODE's own cells stop owning atlas blocks at x127 (x128/136/144 all point at one
    # body tile), so 2x FONT4 (88 px) lost its final E there: the box ends at x136 and the word
    # takes 2x FONT3 (70 px, the same face the CHARACTER SELECT bar uses) - see plate_core's
    # shared-block note.
    0x866588: [("Game mode", 44, 3, 136, 21, 15, 3, 3)],          # match mode 対局モード
    0x825C04: [("Game rules", 20, 3, 156, 21, 15, 3, 3)],        # rules 対局ルール設定
    0x826D4C: [("Game support", 20, 3, 156, 21, 15, 3, 3)],      # support 対局サポート設定
    # pass 80 - the in-match options panel (SELECT -> オプション, tools/routes/freeplay_options.txt
    # f7900): the same 176x24 capsule as the rules/support bars, BG pal bank 1, JP ink x20-154.
    # The JP word's 3-tone gold shading (fill 11 + ramps 8/9/10 and 4/5/6/7) is blanked to the
    # plate and repainted flat, the house rule for modal ink (pass 60).
    0x826468: [("Game options", 20, 3, 156, 21, 15, 11, 3)],    # in-match options 対局オプション設定
    0x82596C: [("Free game", 0, 0, 56, 16, 12, 1, 1)],           # フリー対局 corner tag
    0xEDC908: [("Records", 8, 2, 56, 14, 12, 1, 1)],             # rank records 成績管理 band
    # pass 66 - the three mode-entry CARDS (campaign/free/survival) each carry their mode name
    # as a tilted white label over the card photo: the same HG01 strip + HG04 atlas family as the
    # corner tags, 30x2 cells / 8 atlas blocks, where the label owns the run of cells at the strip
    # head and every cell after it rides one shared blank block (45 cells there). Two of the three
    # were already painted above (0x82596C Free game, 0xE8CDF0 Survival - one record is both the
    # card label and the corner tag); only the campaign card was missed. JP ink measured
    # 7,3-64,13: the label owns cells 1-7 of both rows (blocks 1-7 top, 15-8 bottom - this
    # record's tile order runs right-to-left on the second row); cell 0's block of row 0 is also
    # the blank block 44 other cells ride, so the WORD box starts at x8. The JP label's stroke
    # tails reach plate x0-7 of the second row (cell (0,8), atlas tile 15, a block of its own),
    # so the BLANK box (9th field) covers x0-63 of both rows and clears them (pass 86).
    # body 12, ink 1 with the JP AA ramp 8-11 blanked.
    0x99F8C8: [("Campaign", 8, 0, 64, 16, 12, 1, 1, (0, 0, 64, 16))],
    # pass 112 - the options screen's top-left screen title (route tools/routes/options.txt,
    # settles f2550): the same 30x2 HG01 strip + HG04 atlas family as the campaign card and the
    # corner tags. JP word オプション owns cells 1-6 of both rows (blocks 1-6 on top, 12-7 on the
    # bottom row, which runs right-to-left); cell 0 of each row rides the shared blank block and
    # the JP ink has no tails outside columns 1-6, so the WORD box starts at x8 and needs no
    # wider BLANK box. body 12 = the black strip, ink 1 = white, JP AA ramp 8-11 blanked.
    0xEDD190: [("Options", 8, 0, 56, 16, 12, 1, 1)],           # options title オプション

}
# (scale, font) tried in order; the first that fits the box wins
STYLES = [(2, gfx_font.GLYPHS), (2, gfx_font.FONT4), (2, gfx_font.FONT3),
          (1, gfx_font.GLYPHS), (1, gfx_font.FONT4), (1, gfx_font.FONT3)]
# ... unless a record declares its own order. The rank-records panel already carries a baked
# English word (RANK, 5x7 caps at 1x), so its repainted words match that instead of the
# biggest that fits - and the panel's 8x8 art blocks repeat along the panel, so a 12 px tall
# word would have to sit on shared art.
STYLE_OF = {0xEDDF98: [(1, gfx_font.GLYPHS)],
            # 対局モード: 2x FONT4 (88 px) fits the declared box but its last 10 px land on the
            # plate's repeated body tile, so the guard skips that block and the word loses its
            # final E - 2x FONT3 (70 px) is the widest face whose ink stays on owned cells.
            0x866588: [(2, gfx_font.FONT3)]}


def parse(rom: bytes, map_off: int):
    """(w, h, ents, atlas_off, blocks, bpp, flags) for an HG01 + adjacent HG04 pair."""
    assert rom[map_off:map_off + 4] == b"HG\x01\x00", f"no HG01 at {map_off:#x}"
    w, h = struct.unpack_from("<HH", rom, map_off + 4)
    ents = [struct.unpack_from("<H", rom, map_off + 16 + 2 * i)[0] for i in range(w * h)]
    end = map_off + 16 + 2 * w * h
    m = re.compile(rb"HG\x04\x00").search(rom, end, end + 0x2000)
    assert m, f"{map_off:#x}: no adjacent HG04"
    aoff = m.start()
    blocks, bpp, flags, size = struct.unpack_from("<HHHI", rom, aoff + 4)
    assert bpp in (4, 8) and size == blocks * 64, f"{aoff:#x}: bad HG04 header"
    return w, h, ents, aoff, blocks, bpp, flags


def tile_at(rom, aoff, bpp, tile0, tile):
    """(rom offset, byte length) of one map tile index inside the atlas.

    `tile0` is the map's own first tile index. The HG04 header's u16 is the VRAM *destination*,
    which only equals tile0 * (32 if bpp == 4 else 64) when the plate's BG reads from char block
    0: the campaign mode-entry card (0x99F8C8) streams to VRAM 0x7800 but its map indexes from
    tile 0x1C0 because that BG's char base is 0x4000, so the destination is not the base.
    """
    t = tile - tile0
    if bpp == 8:
        return aoff + 16 + t * 64, 64
    return aoff + 16 + (t // 2) * 64 + (t % 2) * 32, 32


def dec(b, bpp):
    return atlas_codec.dec(b) if bpp == 4 else [list(r) for r in zip(*([iter(b)] * 8))]


def enc(grid, bpp):
    if bpp == 4:
        return atlas_codec.enc(grid)
    return bytes(v % 256 for row in grid for v in row)


def cells(rom, map_off):
    """Every painted map cell: (cell index, screen x, y, rom offset, len, flipx, flipy)."""
    w, h, ents, aoff, blocks, bpp, flags = parse(rom, map_off)
    tile0 = min(e & 0x3FF for e in ents)   # every shipped plate numbers its cells from
    out = []                               # dest/(32|64); the campaign card is the exception
    for i, e in enumerate(ents):
        off, ln = tile_at(rom, aoff, bpp, tile0, e & 0x3FF)
        out.append((i, (i % w) * 8, (i // w) * 8, off, ln, (e >> 14) & 1, (e >> 15) & 1))
    return out, bpp


def repaint(rom: bytearray, map_off: int) -> dict[int, int]:
    """Paint SPEC's words into `rom` (in place); return {rom offset: new byte}."""
    plate_core.check_tables(map_off, [("SPEC", SPEC)])
    grid_cells, bpp = cells(bytes(rom), map_off)
    w, h = struct.unpack_from("<HH", rom, map_off + 4)
    W, H = w * 8, h * 8
    grid = [[0] * W for _ in range(H)]
    for _, cx, cy, off, ln, fx, fy in grid_cells:
        p = dec(bytes(rom)[off:off + ln], bpp)
        if fx:
            p = [r[::-1] for r in p]
        if fy:
            p = p[::-1]
        for y in range(8):
            for x in range(8):
                grid[cy + y][cx + x] = p[y][x]

    changed: dict[int, int] = {}
    for word, x0, y0, x1, y1, body, fill, edge, *rest in SPEC[map_off]:
        # an optional 9th field declares a wider BLANK box: the Japanese ink can run past the
        # run of cells the English word is allowed to paint (atlas blocks get reused), and
        # blanking every cell of a shared block the same way keeps the atlas consistent.
        bx0, by0, bx1, by1 = rest[0] if rest else (x0, y0, x1, y1)
        if body not in {grid[y][x] for y in range(y0, y1) for x in range(x0, x1)}:
            raise SystemExit(f"{map_off:#x}: {body} is not in the box for {word!r} - the plate "
                             f"index moved, re-measure the box")
        for y in range(by0, by1):
            for x in range(bx0, bx1):
                if grid[y][x] != body:
                    grid[y][x] = body                # blank the JP glyph to the plate itself
        g = plate_core.grid_fit(word, STYLE_OF.get(map_off, STYLES), x1 - x0, y1 - y0)
        if g is None:
            raise SystemExit(f"{word!r}: no font/placement fits {x1 - x0}x{y1 - y0} px inside "
                             f"the box declared for it in {map_off:#x}")
        rows, _scale, _font = g
        gw, gh = len(rows[0]), len(rows)
        mx, my = x0 + (x1 - x0 - gw) // 2, y0 + (y1 - y0 - gh) // 2
        spots = sorted(((gx, gy) for gy in range(y0, y1 - gh + 1)
                        for gx in range(x0, x1 - gw + 1)),
                       key=lambda p: abs(p[0] - mx) + abs(p[1] - my))
        for gx, gy in spots:                      # centred first, then nearest
            for dy, row in enumerate(rows):       # the Japanese word's own ink index
                for dx, v in enumerate(row):
                    if v:
                        grid[gy + dy][gx + dx] = fill
            if edge != fill:                      # its outline ring, where it has one
                for y in range(gy - 1, gy + gh + 1):
                    for x in range(gx - 1, gx + gw + 1):
                        if x0 <= x < x1 and y0 <= y < y1 and grid[y][x] == body and any(
                                grid[yy][xx] == fill
                                for yy in range(max(y - 1, 0), min(y + 2, H))
                                for xx in range(max(x - 1, 0), min(x + 2, W))):
                            grid[y][x] = edge
            break

    def encode(c):
        tile = [grid[c[2] + y][c[1]:c[1] + 8] for y in range(8)]
        if c[5]:
            tile = [r[::-1] for r in tile]
        if c[6]:
            tile = tile[::-1]
        return enc(tile, bpp)
    plate_core.check_shared_blocks(changed, grid_cells, encode,
                                   lambda off, ln: bytes(rom)[off:off + ln])
    for a, v in changed.items():
        rom[a] = v
    return changed


def main() -> int:
    ap = argparse.ArgumentParser(prog="gfx_hg04plate", description=__doc__.splitlines()[0])
    ap.add_argument("rom")
    ap.add_argument("--map", type=lambda x: int(x, 0), action="append", required=True)
    ap.add_argument("--out")
    ap.add_argument("--tsv")
    ap.add_argument("--preview")
    a = ap.parse_args()
    from PIL import Image
    rom = bytearray(open(a.rom, "rb").read())
    orig = bytes(rom)
    changed: dict[int, int] = {}
    for map_off in a.map:
        changed.update(repaint(rom, map_off))
    print(f"{len(changed)} bytes changed (HG01+HG04 records "
          f"{', '.join(f'{m:#x}' for m in a.map)})")
    rows = plate_core.runs_from(orig, changed)
    print(f"-> {len(rows)} runs, {sum(len(r[2]) for r in rows)} bytes")
    if a.tsv:
        header = ["# gfx_hg04plate HG01+HG04 BG plates -> English (tools/gfx_hg04plate.py)"]
        for map_off in a.map:
            for word, x0, y0, x1, y1, body, fill, edge, *_rest in SPEC[map_off]:
                header.append(f"#   map {map_off:06X} box {x0},{y0}-{x1},{y1} -> {word} "
                              f"(plate {body}, ink {fill}/{edge})")
        plate_core.write_stage(a.tsv, header, rows)
    if a.out:
        open(a.out, "wb").write(rom)
        print("wrote", a.out)
    if a.preview:
        rows = []
        for map_off in a.map:
            w, h = struct.unpack_from("<HH", rom, map_off + 4)
            grid_cells, bpp = cells(bytes(rom), map_off)
            img = Image.new("RGB", (w * 8, h * 8))
            for _, cx, cy, off, ln, fx, fy in grid_cells:
                p = dec(rom[off:off + ln], bpp)
                if fx:
                    p = [r[::-1] for r in p]
                if fy:
                    p = p[::-1]
                for y in range(8):
                    for x in range(8):
                        img.putpixel((cx + x, cy + y), (p[y][x] * 17 if bpp == 4 else p[y][x],) * 3)
            rows.append(img)
        W = max(i.width for i in rows)
        sheet = Image.new("RGB", (W, sum(i.height + 6 for i in rows)), (60, 60, 60))
        y = 0
        for i in rows:
            sheet.paste(i, (0, y))
            y += i.height + 6
        sheet.resize((W * 3, sheet.height * 3), Image.NEAREST).save(a.preview)
        print("preview", a.preview)
    return 0


if __name__ == "__main__":
    sys.exit(main())
