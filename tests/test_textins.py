"""Phase-5 marker: tools/textins.py places the text/EN overrides into the
0xFB4488 zero tail and repoints the confirm-dialog Yes/No slots (docs/re/text.md
"Phase-5 marker"). On-screen proof: mgba_run.py on the scratch, route
tools/routes/confirm_dialog.txt, shot f1010 reads YES / NO."""
import os
import struct
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))

import textins  # noqa: E402

ROOT = os.path.join(HERE, "..")
ROM = os.path.join(ROOT, "rom", "Hikaru no Go 2 (Japan).gba")
SLOTS = {0x6FB608: "Yes", 0x6FB60C: "No"}  # game-1 title case (g1align)

if not os.path.exists(ROM):
    pytest.skip("needs the shipped ROM", allow_module_level=True)


def test_marker_scratch_repoints_and_decodes():
    rom = open(ROM, "rb").read()
    overrides = textins.read_overrides(os.path.join(ROOT, "text", "EN"))
    marker = [(slot, text) for slot, text in overrides if slot in SLOTS]
    assert dict(marker) == SLOTS, "the two marker slots stay in the overlay"
    new, placed = textins.insert(rom, marker)
    for slot, off, blob in placed:
        want = SLOTS[slot] + "\x00"
        assert struct.unpack_from("<I", new, slot)[0] == 0x08000000 | off
        assert new[off:new.index(b"\x00", off)].decode("cp932") + "\x00" == want
        assert blob == want.encode("cp932")
        assert off >= 0xFB4488, "must land in the zero tail, not over data"
    assert rom[0x6FB608:0x6FB610] != new[0x6FB608:0x6FB610]

def test_inline_story_slot_repoints_too():
    """The campaign bubble slot 0x702F78 - the `0x54` script-opcode operand that
    feeds 「筒井さん！」 (docs/re/text.md, inline pass) - is an ordinary slot: the
    same overlay repoints it. On-screen proof: route campaign_tutorial.txt f4835
    on the scratch reads TSUTSUI! in the blue bubble."""
    rom = open(ROM, "rb").read()
    new, placed = textins.insert(rom, [(0x702F78, "TSUTSUI!")])
    slot, off, blob = placed[0]
    assert (slot, blob) == (0x702F78, "TSUTSUI!\x00".encode("cp932"))
    assert off >= 0xFB4488
    assert struct.unpack_from("<I", new, slot)[0] == 0x08000000 | off
    assert new[off:new.index(b"\x00", off)].decode("cp932") == "TSUTSUI!"


def test_en_accepts_file_and_dir_and_empty_fails():
    ov = textins.read_overrides(os.path.join(ROOT, "text", "EN", "slots.tsv"))
    assert ov == textins.read_overrides(os.path.join(ROOT, "text", "EN")), \
        "--en takes one .tsv or a dir of them"
    with pytest.raises(SystemExit):
        textins.insert(open(ROM, "rb").read(), [])


def test_result_fragments_align_and_keep_their_spaces():
    """Pass 28 (result screen, work/res28/): the winner word is drawn as two
    fragments; pass-32's namechain printer drops a fragment whose pointer is not
    WORD-aligned (work/labelpool/ bisect 2026-11-28: '+Res' at an even-but-not-%4
    cave offset vanished on the f7800 panel). Every string therefore starts at a
    %4 offset and the colour word ships as `B ` / `W ` with its space intact."""
    rom = open(ROM, "rb").read()
    new, placed = textins.insert(rom, [(0x017058, "B "), (0x01705C, "+Res")])
    assert [off % 4 for _, off, _ in placed] == [0, 0], "word-aligned"
    for slot, off, _ in placed:
        assert struct.unpack_from("<I", new, slot)[0] == 0x08000000 | off
    assert new[placed[0][1]:placed[0][1] + 3] == b"B \x00"
    assert new[placed[1][1]:placed[1][1] + 5] == b"+Res\x00"
    vals = dict(textins.read_overrides(os.path.join(ROOT, "text", "EN", "slots.tsv")))
    assert vals[0x017058] == "B ", "the overlay keeps the value's own spaces"
