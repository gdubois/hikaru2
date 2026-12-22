"""pass 59 pins the free-play setup chain's two stages (the bars/corner-tag plate stage and the
match-mode button stage). Round-trip like the other plate tools: painting the base ROM straight
from the SPEC tables must equal what the shipped stages apply, byte for byte. The second test
pins the live-probed block budgets (pass-33's rule): a plate box that grows past the atlas-block
run its cells own paints off the run and silently drops letters, which is exactly how GAME MODE
first shipped clipped - so the measured x-ranges are asserted, not just left in a comment."""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "tools", "shared", "tools"))

import gfx_hg04plate as hp  # noqa: E402
import gfx_hg05plate as gp  # noqa: E402
import plate_core           # noqa: E402

ROM = "rom/Hikaru no Go 2 (Japan).gba"
if not os.path.exists(ROM):
    pytest.skip("needs the shipped game-2 ROM", allow_module_level=True)

BASE = open(ROM, "rb").read()
ROOT = os.path.join(HERE, "..")
BARS = os.path.join(ROOT, "patches", "gfx_freeplay_bars.tsv")
WORDS = os.path.join(ROOT, "patches", "gfx_freeplay_words.tsv")

MAPS = [0x83CEE8, 0x866588, 0x825C04, 0x826D4C, 0x826468, 0x82596C, 0xEDC908]
# 0x868A80 (the NEW badge) is owned by patches/gfx_newbadge.tsv, not this stage
PAIRS = [0x868320, 0x868560, 0x8687F0]


def apply_stage(path):
    rom = bytearray(BASE)
    for line in open(path, encoding="utf-8"):
        if not line.strip() or line.startswith("#"):
            continue
        off, old, new = line.rstrip("\n").split("\t")
        off, old, new = int(off), bytes.fromhex(old), bytes.fromhex(new)
        assert rom[off:off + len(old)] == old, f"stage drift at {off:#x}"
        rom[off:off + len(new)] = new
    return rom


def paint(maps=None, pairs=None):
    rom = bytearray(BASE)
    for m in maps or []:
        hp.repaint(rom, m)
    for p in pairs or []:
        gp.repaint(rom, p)
    return rom


def test_bars_stage_round_trips_from_spec():
    assert bytes(paint(maps=MAPS)) == bytes(apply_stage(BARS))


def test_word_stage_round_trips_from_spec():
    assert bytes(paint(pairs=PAIRS)) == bytes(apply_stage(WORDS))


def test_measured_block_budgets():
    """The plate boxes stay inside the atlas-block runs their cells own: live probes at the
    anchor frames, plus the cell/tile tables (0x866588's cells stop owning blocks at x127 - the
    plate repeats one body tile from x128 - so its box ends at x136)."""
    box = lambda m: hp.SPEC[m][0][1:5]
    assert box(0x83CEE8) == (20, 3, 156, 21)
    assert box(0x866588) == (44, 3, 136, 21)
    assert box(0x825C04) == (20, 3, 156, 21)
    assert box(0x826D4C) == (20, 3, 156, 21)
    # the 240x16 strips: only the leading cells own their blocks (56 px / 48 px of word room)
    assert box(0x82596C) == (0, 0, 56, 16)
    assert box(0xEDC908) == (8, 2, 56, 14)
    assert box(0x826468) == (20, 3, 156, 21)


def plate_grid(rom, map_off):
    cells, bpp = hp.cells(bytes(rom), map_off)
    w, h = hp.parse(bytes(rom), map_off)[:2]
    g = [[0] * (w * 8) for _ in range(h * 8)]
    for _, cx, cy, off, ln, fx, fy in cells:
        p = hp.dec(bytes(rom)[off:off + ln], bpp)
        if fx:
            p = [r[::-1] for r in p]
        if fy:
            p = p[::-1]
        for y in range(8):
            for x in range(8):
                g[cy + y][cx + x] = p[y][x]
    return g


def test_no_word_is_silently_clipped():
    """A box that reaches atlas cells the plate does not own paints nothing there (the shared
    block is skipped), which is how GAME MODE first shipped as GAME MOD. The drawn ink must span
    the whole typeset canvas - every word here begins and ends with an inked column."""
    for map_off in MAPS:
        word, x0, y0, x1, y1, body, fill, edge = hp.SPEC[map_off][0][:8]
        rom = bytearray(BASE)
        hp.repaint(rom, map_off)
        before, after = plate_grid(BASE, map_off), plate_grid(rom, map_off)
        ink = [(x, y) for y, row in enumerate(after) for x, v in enumerate(row)
               if v == edge and before[y][x] != edge]
        g = plate_core.grid_fit(word, hp.STYLE_OF.get(map_off, hp.STYLES), x1 - x0, y1 - y0)
        assert g, f"{map_off:#x}: no style fits {word!r}"
        # a word whose ink and outline are different indices (the gold word + black ring) gains a
        # 1px ring on each side; a flat word (fill == edge, the other bars) has no ring.
        pad = 2 if fill != edge else 0
        span = max(x for x, _ in ink) - min(x for x, _ in ink) + 1
        assert span == len(g[0][0]) + pad, f"{word!r}: ink spans {span}px, canvas is {len(g[0][0])}px"


MATCHBARS = os.path.join(ROOT, "patches", "gfx_matchbars.tsv")
MENU_PAIR = 0xB736CC


def test_select_menu_stage_round_trips_from_spec():
    assert bytes(paint(pairs=[MENU_PAIR])) == bytes(apply_stage(MATCHBARS))


def test_select_menu_words_centred_on_their_pills():
    """Rule 16: the pause/rules pill art is untouched JP; each word's VISIBLE ink
    must centre on its capsule (interiors x6..74 and x82..150, centres 40 and 116,
    tools/shared/tools/pillcapsules.py over the work/gfx/p96 shots) within 2 px. x_attr = the 2nd
    u16 of each HG02 item record. Pass 96: the ink extent is the atlas PIXELS; counting
    a tile row that holds any ink also counts the canvas's zero-padded columns, which
    read `End game` as spanning 13-68 where the screen shows 20-66 and waved a uniform
    3 px right hug through this gate."""
    BIAS = 3      # x_attr is OBJ-group-relative; the engine draws this panel 3 px right
                  # of it (shot canvas starts at x16, the record says 13:
                  # work/gfx/p96/survival_game f8000)
    import atlas_codec
    import hg05
    rom = paint(pairs=[MENU_PAIR])
    labels, runs, _, data_off = hg05.parse(bytes(rom), MENU_PAIR)
    for word, idxs in gp.SPEC[MENU_PAIR].items():
        cols = []
        for i in idxs:
            off, ln = runs[i]
            w, h = hg05.item_dims(labels[i], ln // 32)
            if ln // 32 == 1 and (w, h) == (8, 8):
                continue  # blanked kana rider, no ink
            x = (rom[MENU_PAIR + 0x10 + i * 8 + 2] |
                  (rom[MENU_PAIR + 0x10 + i * 8 + 3] << 8)) & 0x1FF
            for t in range(ln // 32):
                for row in atlas_codec.dec(
                        bytes(rom)[data_off + off + t * 32:][:32]):
                    for px, v in enumerate(row):
                        if v:
                            cols.append(x + (t % (w // 8)) * 8 + px)
        centre = (min(cols) + max(cols)) / 2
        pill = 40 if max(cols) < 80 else 116
        assert abs(centre + BIAS - pill) <= 2, f"{word}: ink centre {centre}+{BIAS} vs pill {pill}"
