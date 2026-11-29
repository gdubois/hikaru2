"""gfx_hg05plate repaints the OBJ label bars of every HG02+HG05 label pair in its SPEC table
(pass 15: the in-match SELECT menu; pass 19: the main-menu mode bars, the mode-entry bars, the
management submenu bars, the options bars). Pins the pipeline: the swap is in-place (only bytes
inside the record's run move), palette-safe (every ink index is one the JP glyphs already used),
the emitted stage reproduces the patched ROM exactly through gfxpatch, and the shipped
`patches/gfx_*.tsv` stages still match the SPEC table (docs/re/graphics.md §Redraw pipeline).
"""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "tools", "shared", "tools"))

import gfx_hg05plate as gp  # noqa: E402
import gfxpatch   # noqa: E402
import hg05       # noqa: E402
from audit import gfx_stages  # noqa: E402

ROM = "rom/Hikaru no Go 2 (Japan).gba"
if not os.path.exists(ROM):
    pytest.skip("needs the shipped game-2 ROM", allow_module_level=True)

BASE = open(ROM, "rb").read()
ROOT = os.path.join(HERE, "..")


def run_window(pair):
    """(lo, hi) of the pair's HG05 tile-data window in the base ROM."""
    _, rel, _, do = hg05.parse(BASE, pair)
    return do, do + sum(ln for _, ln in rel)


@pytest.mark.parametrize("pair", sorted(set(gp.SPEC) | set(gp.TOGGLES) | set(gp.BANDS)))
def test_swap_is_in_place_and_palette_safe(pair, tmp_path):
    rom = bytearray(BASE)
    runs, changed = gp.repaint(rom, pair)
    lo, hi = run_window(pair)
    # rule 16: a shifted word also moves its x_attr u16s (2nd u16 of each item)
    attrs = {pair + 0x10 + i * 8 + 2 + b
             for w, ix in gp.SPEC.get(pair, {}).items()
             if gp.ATTR_DX.get(pair, {}).get(w) for i in ix for b in (0, 1)}
    # 1. every moved byte lies inside the record's tile run (no repointing, same size)
    assert all(lo <= a < hi or a in attrs for a in changed), \
        "swap must stay inside the HG05 run or the pair's x_attr slots"
    # 2. palette-safe: each new byte's nibbles are indices the JP run already used
    jp_idx = {v >> s & 15 for v in BASE[lo:hi] for s in (0, 4)}
    for a, v in changed.items():
        if a in attrs:
            continue  # x_attr bytes are coordinates, not pixels
        for s in (0, 4):
            assert (v >> s) & 15 in jp_idx, f"new index at {a:#x} not in the JP palette"
    # 3. every bar in the SPEC row drew ink
    assert any(changed.values()), f"pair {pair:#x} painted nothing"
    # 4. the emitted stage round-trips: gfxpatch reproduces the patched ROM byte-for-byte
    tsv = tmp_path / "stage.tsv"
    off, hi = min(changed), max(changed)
    data = bytes(rom[a] for a in range(off, hi + 1))  # boxes can leave untouched gaps
    orig = BASE[off:off + len(data)]
    tsv.write_text(f"0x{off:06X}\t{orig.hex()}\t{data.hex()}\n", encoding="ascii")
    out = tmp_path / "patched.gba"
    gfxpatch.patch(ROM, str(tsv), str(out))
    assert out.read_bytes() == bytes(rom), "stage must reproduce gfx_hg05plate's patch exactly"


def test_shipped_stages_still_match_the_spec():
    """The build's gfx stages must be exactly what the SPEC table paints today."""
    built = bytearray(BASE)
    for stage in gfx_stages():
        for row in open(os.path.join(ROOT, stage), encoding="utf-8"):
            if not row.strip() or row.startswith("#"):
                continue
            off, old, new = row.rstrip("\n").split("\t")
            off, old, new = int(off), bytes.fromhex(old), bytes.fromhex(new)
            assert built[off:off + len(old)] == old, f"stage drift at {off:#x}"
            built[off:off + len(new)] = new
    painted = bytearray(BASE)
    for pair in sorted(set(gp.SPEC) | set(gp.TOGGLES) | set(gp.BANDS)):
        gp.repaint(painted, pair)
    for pair in sorted(set(gp.SPEC) | set(gp.TOGGLES) | set(gp.BANDS)):
        lo, hi = run_window(pair)
        assert built[lo:hi] == painted[lo:hi], (
            f"pair {pair:#x}: regenerate its patches/*.tsv from SPEC (tools/gfx_hg05plate.py)")


def test_menu_mode_bars_letter_dark_on_their_light_face():
    """Pass 97: the four main-menu mode bars sit on a near-white pill face (E7E7E7), so their ink
    must be one of the dark OBJ-palette-12 indices JP's own katakana use - 4 = 393939, 3 = 292929,
    measured byte-identical at the main menu and the Management submenu (one OBJ palette, the pair
    loaded once). MANAGEMENT's katakana are white (15) inside a dark outline and the white body
    wins the modal count, so modal ink lettered it flat white: 1.24:1 against that face. The INK
    table declares 4 for it; the other three bars reach dark indices modally on their own."""
    for pair in (0xF71B30, 0xF717E0, 0xF71490, 0xF71140):
        rom = bytearray(BASE)
        gp.repaint(rom, pair)
        lo, hi = run_window(pair)
        idx = {v >> s & 15 for v in rom[lo:hi] for s in (0, 4)}
        assert idx <= {0, 3, 4}, f"pair {pair:#x}: light ink on a light bar: {sorted(idx)}"


def test_band_word_splits_across_items_and_shared_copies_agree():
    """BANDS-per-item (pass 35): 対局用's word spans its 32x16 + 16x16 items - ink must
    reach the right columns of the 32x16 item AND the left columns of the 16x16 one, and
    the pair's height-8 underline-bar items must stay byte-identical. The five 玄武..麒麟
    set-title pairs ship byte-identical copies of the 碁石 tile (obj#17 matched it at five
    ROM offsets); each pair streams it at its own set's turn, so the JP copies must agree
    in the BASE ROM and each painted copy must carry ink (its set's word slice)."""
    painted = bytearray(BASE)
    for pair in sorted(gp.BANDS):
        gp.repaint(painted, pair)
    labels, rel, _, do = hg05.parse(BASE, 0xECAEE8)
    bar_a, bar_b = rel[0], rel[1]           # 16x8 + 32x8 underline items
    for rb in (bar_a, bar_b):
        assert painted[do + rb[0]:do + rb[0] + rb[1]] == BASE[do + rb[0]:do + rb[0] + rb[1]], \
            "the underline bar must survive the word rewrite"
    base32 = do + rel[3][0]
    changed = [a for a in range(base32, base32 + rel[3][1]) if painted[a] != BASE[a]]
    assert changed and max(changed) - base32 > rel[3][1] - 32, \
        "FOR PLAY must bleed into the last columns of the 32x16 item (canvas split)"
    sets = (0xECC3E8, 0xECC628, 0xECC868, 0xECCAA8, 0xECCCE8)
    spans = [hg05.parse(BASE, p) for p in sets]
    jp0 = tuple(BASE[spans[0][3] + spans[0][1][0][0]:
                    spans[0][3] + spans[0][1][0][0] + spans[0][1][0][1]])
    for p, (_, rel_p, _, do_p) in zip(sets, spans):
        base_span = tuple(BASE[do_p + rel_p[0][0]:do_p + rel_p[0][0] + rel_p[0][1]])
        assert base_span == jp0, f"set pair {p:#x}: the shipped 碁石 tile copy differs"
        en = painted[do_p + rel_p[0][0]:do_p + rel_p[0][0] + rel_p[0][1]]
        assert bytes(en) != bytes(base_span), f"set pair {p:#x}: no EN ink on its right item"
