"""SRAM save patching (tools/mgba_sav.py): the field widths and the end-of-save guard
are what a seeded rank-points run depends on."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import mgba_sav  # noqa: E402


def test_fields_write_little_endian_at_the_chosen_width(tmp_path):
    src = tmp_path / "a.sav"
    src.write_bytes(bytes(16))
    mgba_sav.main([str(src), "--set", "2:0x1234", "--set", "6:255"])  # default -w 2
    mgba_sav.main([str(src), "--set", "9:0xAB", "-w", "1"])
    b = src.read_bytes()
    assert b[2:4] == b"\x34\x12"
    assert b[6:8] == b"\xff\x00"
    assert b[9] == 0xAB
    assert len(b) == 16  # a save keeps its size, or the emulator rejects it


def test_pasting_wide_leaves_the_neighbouring_bytes_alone(tmp_path):
    src = tmp_path / "a.sav"
    src.write_bytes(bytes(16))
    mgba_sav.main([str(src), "--set", "10:0x10000", "-w", "4"])
    assert src.read_bytes()[10:14] == b"\x00\x00\x01\x00"
    assert src.read_bytes()[14] == 0


def test_offset_past_the_end_is_refused(tmp_path):
    src = tmp_path / "a.sav"
    src.write_bytes(bytes(4))
    try:
        mgba_sav.main([str(src), "--set", "3:1", "-w", "2"])
    except SystemExit as e:
        assert "past end" in str(e)
    else:
        raise AssertionError("no SystemExit")
    assert src.read_bytes() == bytes(4)


def test_out_writes_a_copy(tmp_path):
    src = tmp_path / "a.sav"
    src.write_bytes(bytes(8))
    dst = tmp_path / "sub" / "b.sav"
    mgba_sav.main([str(src), "--set", "0:7", "--out", str(dst)])
    assert src.read_bytes() == bytes(8)
    assert dst.read_bytes()[0] == 7


def test_a_patched_block_gets_its_checksum_entry_fixed(tmp_path):
    # The loader compares each block against table byte 0x104+k, so a seeded stat in a
    # stale block is silently dropped on load - every --set has to re-derive the table.
    src = tmp_path / "a.sav"
    b = bytearray(bytes(0x300))
    b[0x281] = 0x40                     # block 1 = 0x280, the stats block on this ROM
    src.write_bytes(bytes(b))           # table left all-zero: entry 1 is stale
    mgba_sav.main([str(src), "--set", "0x290:7", "-w", "1"])
    b = src.read_bytes()
    assert b[0x290] == 7
    assert b[0x105] == (0x40 + 7) & 0xFF
    assert b[0x104] == 0                # block 0 is empty; its entry stays 0
