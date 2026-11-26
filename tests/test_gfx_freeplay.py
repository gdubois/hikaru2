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

ROM = "rom/Hikaru no Go 2 (Japan).gba"
if not os.path.exists(ROM):
    pytest.skip("needs the shipped game-2 ROM", allow_module_level=True)

BASE = open(ROM, "rb").read()
ROOT = os.path.join(HERE, "..")
BARS = os.path.join(ROOT, "patches", "gfx_freeplay_bars.tsv")
WORDS = os.path.join(ROOT, "patches", "gfx_freeplay_words.tsv")

MAPS = [0x83CEE8, 0x866588, 0x825C04, 0x826D4C, 0x82596C, 0xEDC908]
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
    """The plate boxes stay inside the atlas-block runs their cells own (sentinel-fill probes at
    f1900/f2350/f2600/f3500/f2450); 0x866588's run is clipped by the orb caps."""
    box = lambda m: hp.SPEC[m][0][1:5]
    assert box(0x83CEE8) == (20, 3, 156, 21)
    assert box(0x866588) == (44, 3, 144, 21)
    assert box(0x825C04) == (20, 3, 156, 21)
    assert box(0x826D4C) == (20, 3, 156, 21)
    # the 240x16 strips: only the leading cells own their blocks (56 px / 48 px of word room)
    assert box(0x82596C) == (0, 0, 56, 16)
    assert box(0xEDC908) == (8, 2, 56, 14)
