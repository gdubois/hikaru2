"""gfx_hg04plate repaints the words baked into HG01-map + HG04-atlas BG plates (pass 23: the
mode-entry title banners, the options banner, the rank-records right panel). Pins the pipeline:
the swap is in-place (only bytes inside the plate's own atlas payload move), palette-safe (no
byte gains an index the JP art did not already show, other than the plate/ink indices SPEC
declares), and the shipped `patches/gfx_*.tsv` stages still match the SPEC table
(docs/re/graphics.md §Redraw pipeline).
"""
import os
import struct
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "tools", "shared", "tools"))

import gfx_hg04plate as hp  # noqa: E402
from audit import gfx_stages  # noqa: E402

ROM = "rom/Hikaru no Go 2 (Japan).gba"
if not os.path.exists(ROM):
    pytest.skip("needs the shipped game-2 ROM", allow_module_level=True)

BASE = open(ROM, "rb").read()
ROOT = os.path.join(HERE, "..")


def atlas_window(map_off):
    """(lo, hi) of the plate's HG04 tile payload in the base ROM."""
    _, _, _, aoff, blocks, _, _ = hp.parse(BASE, map_off)
    return aoff + 16, aoff + 16 + blocks * 64


def test_mode_card_stage_is_what_spec_paints():
    """The campaign card label stage (pass 66) is exactly what SPEC paints - pinned here so the
    swap is proved round-trip even before the stage is wired into build.py's GFX_STAGES."""
    stage = bytearray(BASE)
    for row in open(os.path.join(ROOT, "patches", "gfx_mode_cards.tsv"), encoding="utf-8"):
        if not row.strip() or row.startswith("#"):
            continue
        off, old, new = row.rstrip("\n").split("\t")
        off, old, new = int(off), bytes.fromhex(old), bytes.fromhex(new)
        assert stage[off:off + len(old)] == old, f"stage drift at {off:#x}"
        stage[off:off + len(new)] = new
    assert bytes(stage) != bytes(BASE), "the stage must repaint the campaign card label"
    painted = bytearray(BASE)
    hp.repaint(painted, 0x99F8C8)
    lo, hi = atlas_window(0x99F8C8)
    assert stage[lo:hi] == painted[lo:hi], (
        "patches/gfx_mode_cards.tsv: regenerate from SPEC (tools/gfx_hg04plate.py "
        "ROM --map 0x99F8C8 --tsv patches/gfx_mode_cards.tsv)")


# The pools pass 55 blamed for a "shared glyph pool smeared by in-place paint" - its base
# error was root-caused and fixed in pass 67. Pinning them here keeps a future painter from
# re-introducing the smear: the campaign card label owns its own 8-block atlas, so painting
# the card may not touch a byte of these shared atlases.
SHARED_POOLS = [0x99C2E0, 0x98DE78, 0x993A78, 0xF577D0]


def pool_window(off):
    """(lo, hi) of an HG04 tile payload in the base ROM."""
    assert BASE[off:off + 4] == b"HG\x04\x00", f"no HG04 at {off:#x}"
    blocks = struct.unpack_from("<H", BASE, off + 4)[0]
    return off + 16, off + 16 + blocks * 64


def test_campaign_card_paint_leaves_the_shared_pools_untouched():
    rom = bytearray(BASE)
    changed = hp.repaint(rom, 0x99F8C8)
    assert changed, "the campaign card painted nothing"
    for lo, hi in (pool_window(p) for p in SHARED_POOLS):
        hit = [a for a in changed if lo <= a < hi]
        assert not hit, (f"card paint touches shared pool {hit[0]:#x} - the pass-55 smear "
                         f"is back; the card label lives in its own atlas")
    # the shipped stage obeys the same rule (the build applies rows, not the tool)
    for row in open(os.path.join(ROOT, "patches", "gfx_mode_cards.tsv"), encoding="utf-8"):
        if not row.strip() or row.startswith("#"):
            continue
        off = int(row.split("\t", 1)[0])
        assert all(not (lo <= off < hi) for lo, hi in
                   (pool_window(p) for p in SHARED_POOLS)), \
            f"stage row at {off:#x} lands inside a shared pool"
    # and the card's own atlas is not one of them (carrier identity, pinned at f2920)
    assert atlas_window(0x99F8C8) not in [pool_window(p) for p in SHARED_POOLS]


@pytest.mark.parametrize("map_off", sorted(hp.SPEC))
def test_swap_is_in_place_and_palette_safe(map_off):
    rom = bytearray(BASE)
    changed = hp.repaint(rom, map_off)
    lo, hi = atlas_window(map_off)
    # 1. every moved byte lies inside the plate's own atlas payload (no repoint, same size)
    assert changed, f"map {map_off:#x} painted nothing"
    assert all(lo <= a < hi for a in changed), "swap must stay inside the HG04 payload"
    # 2. palette-safe: a byte's indices may only be ones it already had, or the declared ones
    _, _, _, _, _, bpp, _ = hp.parse(BASE, map_off)
    bits = (0, 4) if bpp == 4 else (0,)
    declared = {v for row in hp.SPEC[map_off] for v in row[5:]}
    mask = 15 if bpp == 4 else 255
    for a, v in changed.items():
        for s in bits:
            old = BASE[a] >> s & mask                 # the same pixel's Japanese index
            assert v >> s & mask in {old} | declared, f"new index at {a:#x} is not in the JP art"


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
    for map_off in hp.SPEC:
        hp.repaint(painted, map_off)
    for map_off in hp.SPEC:
        lo, hi = atlas_window(map_off)
        assert built[lo:hi] == painted[lo:hi], (
            f"map {map_off:#x}: regenerate its patches/*.tsv from SPEC (tools/gfx_hg04plate.py)")
