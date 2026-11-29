"""pass 80 pins the file-select card's name-row offsets. The card composer (routine 0x080358A4)
filled its two name fields from a whole-block copy of the match record at 0x0202A064, reading the
record's OLD name slots (+0x24/+0x30, reached as sb+0x74/sb+0x80). pass 32's code_namechain moved
the names to +0xA0/+0xB0 and left those slots zero, so `%s` got empty strings and both rows went
blank in English (the card still drew the stone markers and both scores). The stage re-points the
two offset immediates through the live r8 (= sb+0x50, the block base). Applying it to the base ROM
here and decoding the two sites is what catches a dropped row or a drifting anchor - a silent
regression is a card with no names on it."""
import os
import struct

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROM = os.path.join(HERE, "..", "rom", "Hikaru no Go 2 (Japan).gba")
STAGE = os.path.join(HERE, "..", "patches", "code_cardname.tsv")
if not os.path.exists(ROM):
    pytest.skip("needs the shipped game-2 ROM", allow_module_level=True)


def patched():
    rom = bytearray(open(ROM, "rb").read())
    for line in open(STAGE, encoding="utf-8"):
        if not line.strip() or line.startswith("#"):
            continue
        off, old, new = line.rstrip("\n").split("\t")
        off, old, new = int(off), bytes.fromhex(old), bytes.fromhex(new)
        assert len(old) == len(new) == 2, f"row at {off:#x} is not an in-place immediate"
        assert rom[off:off + len(old)] == old, f"stage drift at {off:#x}"
        rom[off:off + len(new)] = new
    return rom


def test_the_card_reads_the_relocated_name_slots():
    rom = patched()
    for at in (0x358D6, 0x358F6):            # mov r2, sb -> mov r2, r8
        assert struct.unpack_from("<H", rom, at)[0] == 0x4642, f"{at:#x}"
    assert struct.unpack_from("<H", rom, 0x358D8)[0] == 0x32A0   # adds r2, #0xA0 (record +0x24)
    assert struct.unpack_from("<H", rom, 0x358F8)[0] == 0x32B0   # adds r2, #0xB0 (record +0x30)
