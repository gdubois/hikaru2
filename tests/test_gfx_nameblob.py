"""gfx_nameblob repaints the words baked into the name-entry art blob (pass 26), now
through tools/shared/tools/plate_core (pass 37). Pins the stage round-trip like the other two plate
tools: repainting the base ROM's `pills` stage and writing the changed bytes through the
core must reproduce the shipped `patches/gfx_nameentry_pills.tsv` rows byte-for-byte, and
the validation must raise before painting: a box the sweep map does not attribute to one
tile (carrier slack), and a declared face index the blob no longer shows. The stage's write set is confined to
each capsule row's face span, so the pill cap/bevel chrome stays byte-identical (playtest
bug 2 fix, pass 50)."""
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


def test_kana_pill_labels_blanked():
    """Ruling 13: the HIRAGANA/KATAKANA pills are dead affordances - the stage blanks
    their JP labels to the face and sets no ink there; only A-Z 0-9 keeps glyphs."""
    rom = bytearray(BASE)
    tiles = nb.load_map(MAP)
    nb.repaint(rom, tiles, "pills")
    px2rom = {(x + dx, y + dy): off + dy * 8 + dx
              for off, (x, y) in tiles.items() for dx in range(8) for dy in range(8)}
    inks = [(x, y) for (x, y), off in px2rom.items() if rom[off] == 7 and BASE[off] != 7]
    assert inks, "fixture: A-Z 0-9 ink should be set"
    assert all(x >= 188 for x, _ in inks), "ink outside the A-Z 0-9 pill (x188-223)"
    for x, y in [(121, 117), (157, 117)]:   # declared label boxes: no ink pixels at all
        assert not [1 for px in range(x, x + 30) for py in range(y, y + 8)
                    if (px, py) in px2rom and rom[px2rom[(px, py)]] == 7 and BASE[px2rom[(px, py)]] != 7]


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
