"""The cursor-x writer at 0x370FC must stay untouched by every build stage.

Pass 163 shipped patches/code_cursorstride.tsv - a 2-byte NOP of the `lsls r1, r1,
#1` at 0x37106 that turns the circle's 130 + 14n stride into 130 + 7n. On the
proof harness that patch kills name-entry keyboard input outright: the count byte
0x0202A9C0 stays 0 and the cursor row/col never move on any route, while the same
build minus the stage types on the same route (pass 164 bisect, 12+ runs, perfect
correlation). The stage was reverted and quarantined in docs/re/rejected/; these
tests pin that no active stage can write the writer site again, so the input-killing
patch cannot come back silently. The cursor-position complaint itself (circle at
130 + 14n while the glyph slots step 7n) stays OPEN until a fix is proven with
live typing - see docs/passes/pass-164.
"""
import os
import re

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
ROM = os.path.join(REPO, "rom", "Hikaru no Go 2 (Japan).gba")
BUILD = os.path.join(REPO, "build.py")
REJECTED = os.path.join(REPO, "docs", "re", "rejected", "code_cursorstride.tsv")
if not os.path.exists(ROM):
    pytest.skip("needs the shipped game-2 ROM", allow_module_level=True)

SITE = 0x37106          # the doubled-stride thumb instruction (lsls r1, r1, #1)
WRITER = 0x370FC        # cursor-x writer: count load -> stride -> record setter call
DOUBLING = bytes.fromhex("4900")
NOP = bytes.fromhex("00bf")


def _stage_list():
    src = open(BUILD, encoding="utf-8").read()
    return re.findall(r'"(patches/[^"]+\.tsv)"', src)


def _rows(path):
    out = []
    for row in open(path, encoding="utf-8"):
        if not row.strip() or row.startswith("#"):
            continue
        off, old, new = row.rstrip("\n").split("\t")
        out.append((int(off), bytes.fromhex(old), bytes.fromhex(new)))
    return out


def _staged():
    rom = bytearray(open(ROM, "rb").read())
    for st in _stage_list():
        for off, old, new in _rows(os.path.join(REPO, st)):
            assert rom[off:off + len(old)] == old, f"drift at {off:#x} ({st})"
            rom[off:off + len(new)] = new
    return rom


def test_no_active_stage_is_the_cursorstride_patch():
    assert "patches/code_cursorstride.tsv" not in _stage_list()


def test_no_active_stage_writes_the_writer_site():
    for st in _stage_list():
        for off, _old, _new in _rows(os.path.join(REPO, st)):
            assert off != SITE, f"{st} writes the cursor-x writer site again"


def test_the_staged_rom_still_carries_the_doubled_stride():
    rom = _staged()
    assert rom[SITE:SITE + 2] == DOUBLING, (
        "a stage removed the doubling at 0x37106 without a live-typing proof")


def test_the_rejected_stage_is_quarantined_and_marked():
    assert os.path.exists(REJECTED)
    head = open(REJECTED, encoding="utf-8").read(400)
    assert "REJECTED" in head and "kills name-entry keyboard input" in head