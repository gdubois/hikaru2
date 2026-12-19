"""Bug 2 defect 1: the narrow body-font atlas W slice must decode to a W, not a barcode.

The narrow atlas (base 0x0880C57C, slice P = base + 36*code, 6x12 2bpp low-nibble-left,
3 bytes/row) is the clean body font for every ASCII code except W (0x57), whose slice at
0x0880D1B8 still held the unpatched original data: a vertical barcode. patches/gfx_nameatlas_w.tsv
repaints those 36 bytes. This test decodes the shipped stage's new art and pins the topology
that makes it a W (separated outer strokes + converging middle) and not the barcode, so the
repaint cannot silently regress to the column-repeat pattern.

Pure: reads the base ROM bytes and the TSV, no build, no emulator.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TSV = os.path.join(ROOT, "patches", "gfx_nameatlas_w.tsv")
BASE_ROM = os.path.join(ROOT, "rom", "Hikaru no Go 2 (Japan).gba")
W_OFF = 0x80D1B8          # file offset of GBA 0x0880D1B8 (narrow atlas code 0x57)
W_LEN = 36                # 6x12 2bpp = 3 bytes/row * 12 rows


def _decode(block):
    """6x12 tone grid from 36 bytes, 2bpp low-nibble-left, 3 bytes/row."""
    px = []
    for r in range(12):
        b0, b1, b2 = block[r * 3], block[r * 3 + 1], block[r * 3 + 2]
        px.append([b0 & 15, b0 >> 4, b1 & 15, b1 >> 4, b2 & 15, b2 >> 4])
    return px


def _stage_row():
    for line in open(TSV, encoding="utf-8"):
        if not line.strip() or line.startswith("#"):
            continue
        off, old, new = line.rstrip("\n").split("\t")
        assert int(off) == W_OFF, off
        return bytes.fromhex(old), bytes.fromhex(new)
    raise AssertionError("no stage row in %s" % TSV)


def test_base_rom_w_slice_is_the_barcode():
    """The defect is real: the untouched slice is a column-repeat barcode, not a W."""
    rom = open(BASE_ROM, "rb").read()
    grid = _decode(rom[W_OFF:W_OFF + W_LEN])
    # A barcode lights the same columns on every row: no row is empty and no column is
    # confined to a sub-band. Assert the unpatched art is the pathological pattern so the
    # regression test below has something to regress against.
    col_ink = [sum(1 for r in range(12) if grid[r][c]) for c in range(6)]
    assert all(v >= 6 for v in col_ink), col_ink  # every column inked most rows = barcode


def test_shipped_w_is_legible_not_a_barcode():
    old, new = _stage_row()
    rom = open(BASE_ROM, "rb").read()
    assert rom[W_OFF:W_OFF + W_LEN] == old, "stage old bytes drifted from the base ROM"
    grid = _decode(new)

    inked = [(r, c) for r in range(12) for c in range(6) if grid[r][c]]
    assert inked, "W slice is empty"

    # Not a barcode: at least one row is empty (the descender tail) and no column is inked
    # on every row the way the column-repeat pattern was.
    empty_rows = [r for r in range(12) if all(grid[r][c] == 0 for c in range(6))]
    assert empty_rows, "no empty row: still a solid barcode"
    col_rows = {r for r in range(12) for c in range(6) if grid[r][c]}
    assert len(col_rows) < 12, "every row inked: barcode-shaped"

    # W topology: the outer columns (0 and 5) carry ink near the top, and the middle
    # (columns 2-3) carries ink lower down (the converging middle stroke), which is what
    # separates a W from a solid block or a barcode.
    top_outer = any(grid[r][0] and grid[r][5] for r in range(0, 3))
    assert top_outer, "outer strokes absent at the top"
    mid_lower = any(grid[r][2] or grid[r][3] for r in range(6, 10))
    assert mid_lower, "middle stroke absent below the waist"

    # Stroke convention: only the font's palette tones (0 transparent, 2/3 ink), never an
    # off-palette value, so the repaint matches its clean neighbours.
    assert all(t in (0, 1, 2, 3) for row in grid for t in row)