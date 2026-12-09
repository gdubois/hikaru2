"""gfx_nameblob repaints the words baked into the name-entry art blob (pass 26), now
through tools/shared/tools/plate_core (pass 37). Pins the stage round-trip like the other two plate
tools: repainting the base ROM's `pills` stage and writing the changed bytes through the
core must reproduce the shipped `patches/gfx_nameentry_pills.tsv` rows byte-for-byte, and
the validation must raise before painting: a box the sweep map does not attribute to one
tile (carrier slack), and a declared face index the blob no longer shows. Passes 100 + 103 (ruling
23, bug 1) blank all three dead mode capsules - the two kana capsules (x116-187) and the A-Z
capsule (x188-225) - to the panel grey, so the whole pill row x116-225 draws nothing."""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "tools", "shared", "tools"))

import gfx_nameblob as nb  # noqa: E402
import gfxpatch            # noqa: E402
import plate_core          # noqa: E402

ROM = "rom/Hikaru no Go 2 (Japan).gba"
if not os.path.exists(ROM):
    pytest.skip("needs the shipped game-2 ROM", allow_module_level=True)

BASE = open(ROM, "rb").read()
ROOT = os.path.join(HERE, "..")
MAP = os.path.join(ROOT, "tools", "nameentry_tiles.txt")


def test_stage_round_trips_through_the_core(tmp_path):
    """Paint from the base ROM; the per-byte stage rows must equal the shipped stage's."""
    rom = bytearray(BASE)
    nb.repaint(rom, nb.load_map(MAP), "pills")
    assert bytes(rom) != BASE, "the pills stage painted nothing"
    rows = [(i, BASE[i:i + 1], rom[i:i + 1]) for i in range(len(BASE)) if BASE[i] != rom[i]]
    tsv = tmp_path / "pills.tsv"
    plate_core.write_stage(str(tsv), ["# rom_offset\told_hex\tnew_hex"], rows)
    assert list(gfxpatch.rows(str(tsv))) == list(
        gfxpatch.rows(os.path.join(ROOT, "patches", "gfx_nameentry_pills.tsv")))


def test_all_three_capsules_draw_nothing():
    """Passes 100 + 103 (ruling 23, bug 1) go beyond blanking the labels: all three mode pills
    are dead (alnum is the only mode, and pass 103 removed the A-Z pill from the walk too), so
    their leftover capsules must draw ZERO pixels - the whole pill row x116-225 y112-125 blanks
    to the panel grey (index 5) the capsules sit on, the band is fully attributed (no gaps), and
    the stage still types no glyph ink (7) anywhere in the pill row. Pass 109 (playtest round 4):
    the grey box stops at the pill row - it must NOT reach the OK button's top outline at
    y126-127, which y1=128 clipped ("not fully rendered unless selected")."""
    rom = bytearray(BASE)
    tiles = nb.load_map(MAP)
    nb.repaint(rom, tiles, "pills")
    px2rom = {(x + dx, y + dy): off + dy * 8 + dx
              for off, (x, y) in tiles.items() for dx in range(8) for dy in range(8)}
    assert not [(x, y) for (x, y), off in px2rom.items() if rom[off] == 7 and BASE[off] != 7], \
        "the stage typeset glyphs into the pill row"
    # The whole pill row (HIRA x116-151 + KATA x152-187 + A-Z x188-225) draws nothing: every
    # attributed pixel of x116-225 y112-125 reads panel grey 5, and the band is fully attributed.
    band = [(x, y) for x in range(116, 226) for y in range(112, 126) if (x, y) in px2rom]
    assert len(band) == 110 * 14, "the pill row is not fully attributed to tiles"
    bad = [(x, y) for (x, y) in band if rom[px2rom[(x, y)]] != 5]
    assert not bad, f"capsule pixels not blanked to panel grey: {bad[:4]}"
    # Pass 109 regression: the grey box is exactly the pill row. The OK button's top outline
    # (y126-127) must stay byte-identical to the base ROM - y1=128 overreached into it, so the
    # un-selected OK pill drew without its top edge (the engine's highlight record only redraws
    # the top when the cursor sits on the pill row).
    ok_top = [(x, y) for x in range(116, 226) for y in range(126, 128) if (x, y) in px2rom]
    clipped = [(x, y) for (x, y) in ok_top if rom[px2rom[(x, y)]] != BASE[px2rom[(x, y)]]]
    assert not clipped, f"the grey box clips the OK button's top outline: {clipped[:4]}"


def test_unknown_stage_paints_nothing():
    rom = bytearray(BASE)
    nb.repaint(rom, nb.load_map(MAP), "no-such-stage")
    assert bytes(rom) == BASE


def test_box_crossing_unattributed_art_raises():
    """Carrier slack: drop one tile the sweep attributes inside a declared box - the
    repaint must refuse instead of painting half the pill."""
    tiles = nb.load_map(MAP)
    stage, word, x0, y0, x1, y1 = nb.SPEC[0][:6]
    inside = [off for off, (x, y) in tiles.items()
              if any(x0 <= x + dx < x1 and y0 <= y + dy < y1
                     for dx in range(8) for dy in range(8))]
    assert inside, "the sweep map no longer attributes the declared box to its tiles"
    del tiles[inside[0]]
    with pytest.raises(SystemExit, match="does not attribute"):
        nb.repaint(bytearray(BASE), tiles, stage)


def test_wrong_face_index_raises():
    """The blob moved (or the box was mis-measured): with no face pixel left in the
    declared box the tool must raise before writing anything."""
    rom = bytearray(BASE)
    stage, word, x0, y0, x1, y1, face, ink = nb.SPEC[0][:8]
    tiles = nb.load_map(MAP)
    px2rom = {(x + dx, y + dy): off + dy * 8 + dx
              for off, (x, y) in tiles.items() for dx in range(8) for dy in range(8)}
    assert any(rom[px2rom[(x, y)]] == face
               for x in range(x0, x1) for y in range(y0, y1)), "fixture: box has no face"
    for x in range(x0, x1):
        for y in range(y0, y1):
            rom[px2rom[(x, y)]] = 0 if face else 1
    with pytest.raises(SystemExit, match="face index"):
        nb.repaint(rom, tiles, stage)
