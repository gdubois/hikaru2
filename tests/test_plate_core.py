"""plate_core is the shared core of the three live plate repainters (pass 37): the
word-table membership rule, the carrier-slack rule, the pass-33 shared-block rule, the
advance-centring rule and the stage-TSV grammar. The rules are pinned here on tiny fake
carriers; the byte-level pipeline stays pinned per tool in test_gfx_hg04plate /
test_gfx_hg05plate / test_gfx_nameblob (which paint through this core).
"""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "tools", "shared", "tools"))

import plate_core as pc  # noqa: E402
import gfx_font          # noqa: E402


def test_unknown_word_raises_before_painting():
    tables = [("SPEC", {1: {"A": [0]}}), ("TOGGLES", {})]
    with pytest.raises(SystemExit, match="no word declared"):
        pc.check_tables(2, tables)
    with pytest.raises(SystemExit, match="no word declared"):
        pc.check_tables(1, [])


def test_word_in_two_tables_raises():
    tables = [("SPEC", {1: {"A": [0]}}), ("BANDS", {1: {"B": [(0,)]}})]
    with pytest.raises(SystemExit, match="SPEC and BANDS"):
        pc.check_tables(1, tables)
    assert pc.check_tables(1, [("SPEC", {1: {"A": [0]}}), ("BANDS", {})]) == {1: {"A": [0]}}


def test_check_slack_rejects_unattributed_pixels():
    owned = {(x, y): (x // 8, y // 8) for x in range(16) for y in range(8)}
    pc.check_slack([("WORD", 0, 0, 16, 8)], lambda x, y: owned.get((x, y)))
    with pytest.raises(SystemExit, match="carrier map"):
        pc.check_slack([("WORD", 0, 0, 17, 8)], lambda x, y: owned.get((x, y)))


def test_check_shared_blocks_agreement_and_conflict():
    # one block ridden by two cells; disagreeing encodings must raise, not half-paint
    cells = [(0, 0, 0, 0x40, 32), (1, 8, 0, 0x40, 32)]
    enc = {0: b"\x11" * 32, 1: b"\x22" * 32}
    with pytest.raises(SystemExit, match="shared by cells"):
        pc.check_shared_blocks({}, cells, lambda c: enc[c[0]],
                               lambda off, ln: bytes(ln))
    # agreeing cells record the block's bytes once
    changed = {}
    enc[1] = b"\x11" * 32
    pc.check_shared_blocks(changed, cells, lambda c: enc[c[0]],
                           lambda off, ln: bytes(ln))
    assert set(changed) == set(range(0x40, 0x40 + 32))
    # an unchanged block records nothing
    changed = {}
    enc[0] = enc[1] = b"\x00" * 32
    pc.check_shared_blocks(changed, cells, lambda c: enc[c[0]],
                           lambda off, ln: bytes(ln))
    assert changed == {}


def test_typeset_adv_includes_the_last_advance():
    # pass-31: `advs` carries the last letter's trailing advance, so centring is exact
    grid, gw = pc.typeset_adv("GIRL", (4, 4, 3, 3), gfx_font.FONT3)
    assert gw == 14
    assert [start for start, _ in grid] == [0, 4, 8, 11]
    assert pc.centre(14, gw) == 0
    assert pc.centre(15, 12) == 1          # BOY in a 15 px band


def test_typeset_w_picks_the_widest_fitting_font():
    g = pc.typeset_w("AB", 7, 6, [gfx_font.FONT3])
    assert g is not None and g[1] == 7 and g[2] == 6   # 3px caps, pitch 4: 3+4


def test_grid_fit_falls_back_by_declared_style_order():
    styles = [(2, gfx_font.GLYPHS), (1, gfx_font.GLYPHS)]
    g = pc.grid_fit("AB", styles, 22, 14)  # "AB" at 2x is 22 px wide: 2x wins
    # (the plate tool's scale widens the cells and the advance; the glyph keeps its
    # rows - the shipped banners paint 7 rows of 2x-wide cells, pass 23 as shipped)
    assert g is not None and len(g[0]) == 7 and len(g[0][0]) == 22
    g = pc.grid_fit("AB", styles, 12, 14)  # 22 px wide too much: 1x fallback (11 px)
    assert g is not None and len(g[0]) == 7 and len(g[0][0]) == 11
    assert pc.grid_fit("AB", styles, 4, 14) is None   # 11 px wide at 1x: nothing fits


def test_runs_from_merges_contiguous_bytes():
    orig = bytes(10)
    changed = {2: 1, 3: 2, 4: 3, 7: 4}
    assert pc.runs_from(orig, changed) == [(2, b"\x00\x00\x00", b"\x01\x02\x03"),
                                           (7, b"\x00", b"\x04")]


def test_write_stage_grammar(tmp_path):
    out = tmp_path / "s.tsv"
    pc.write_stage(str(out), ["# provenance", "#   detail"],
                   [(16, b"\xab\xcd", b"\x00\x09")])
    assert out.read_text(encoding="ascii") == "# provenance\n#   detail\n16\tabcd\t0009\n"


def test_adapters_raise_for_unknown_records_and_double_declarations():
    """The membership rule reached through the live adapters (ROM-fixture)."""
    if not os.path.exists(os.path.join(HERE, "..", "rom", "Hikaru no Go 2 (Japan).gba")):
        pytest.skip("needs the shipped game-2 ROM")
    import gfx_hg04plate
    import gfx_hg05plate
    rom = bytearray(b"\x00" * 0x20)
    with pytest.raises(SystemExit, match="no word declared"):
        gfx_hg04plate.repaint(rom, 0x1234)
    with pytest.raises(SystemExit, match="no word declared"):
        gfx_hg05plate.repaint(rom, 0x1234)
    gfx_hg05plate.BANDS[0xB736CC] = {}                    # declared a second time
    try:
        with pytest.raises(SystemExit, match="SPEC and BANDS"):
            gfx_hg05plate.repaint(rom, 0xB736CC)
    finally:
        del gfx_hg05plate.BANDS[0xB736CC]
