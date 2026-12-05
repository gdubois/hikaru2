"""pass 100 (ruling 23, bug 1) pins the name-entry kana lock.

Rulings 13 + 23 killed kana *input*; pass 47's e05 (patches/code_kbddefault.tsv) only moved
the boot *defaults* to alnum, so the two kana mode pills were still drawn and still
selectable - the cursor could walk onto one and A could switch the grid to hiragana /
katakana. This stage finishes ruling 23 in two layers, both in-place edits of the base ROM:

  Layer B (5 halfwords, 0x36BE2..0x36DE0) - the mode-2 name grid's row-5 column walk stops
    short of the kana pills: the column bound drops 6->5, the right edge moves 11->14 and the
    left edge 11->6 then 6->5, and the SELECT block that used to re-enter mode 1 is nopped,
    so no button combination reaches the kana panels any more.
  Layer A (4 words, 0x36FB4/0x36FE0 + the F9 jump table 0x6FB6E8/0x6FB6EC) - the composer's
    char-table pools and the F9 switch's jump slots are re-pointed at the alnum table / body,
    so even a stray mode-2 entry composes fullwidth latin, never kana.

Applying the rows to the base ROM here and decoding each site is what catches a dropped row
or a drifting anchor; the ROM-wide pointer scan is what proves no kana/kata table reference
survives. A silent regression is a name entry that still types kana."""
import os
import struct

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROM = os.path.join(HERE, "..", "rom", "Hikaru no Go 2 (Japan).gba")
KANAOFF = os.path.join(HERE, "..", "patches", "code_kanaoff.tsv")
KBDDEFAULT = os.path.join(HERE, "..", "patches", "code_kbddefault.tsv")
if not os.path.exists(ROM):
    pytest.skip("needs the shipped game-2 ROM", allow_module_level=True)


def _rows(path):
    out = []
    for line in open(path, encoding="utf-8"):
        if not line.strip() or line.startswith("#"):
            continue
        off, old, new = line.rstrip("\n").split("\t")
        out.append((int(off), bytes.fromhex(old), bytes.fromhex(new)))
    return out


def patched(*stages):
    rom = bytearray(open(ROM, "rb").read())
    for path in stages:
        for off, old, new in _rows(path):
            assert len(old) == len(new) and len(old) in (2, 4), \
                f"row at {off:#x} is not an in-place 2/4-byte edit"
            assert rom[off:off + len(old)] == old, f"stage drift at {off:#x}"
            rom[off:off + len(new)] = new
    return rom


def refs(rom, target):
    """How many little-endian u32 pointers to `target` the ROM holds."""
    pat = struct.pack("<I", target)
    n, i = 0, rom.find(pat)
    while i != -1:
        n += 1
        i = rom.find(pat, i + 1)
    return n


def test_the_lock_has_nine_in_place_rows():
    rows = _rows(KANAOFF)
    assert len(rows) == 9, f"expected 9 lock rows, found {len(rows)}"


def test_composer_and_f9_tables_repoint_to_alnum():
    rom = patched(KANAOFF)
    for at, want in ((0x36FB4, 0x0868823C), (0x36FE0, 0x0868823C),
                     (0x6FB6E8, 0x086FB738), (0x6FB6EC, 0x086FB738)):
        assert struct.unpack_from("<I", rom, at)[0] == want, f"{at:#x}"


def test_cursor_walk_stops_short_of_the_kana_pills():
    rom = patched(KANAOFF)
    for at, want in ((0x36BE2, 0x2A05), (0x36C04, 0x200E), (0x36C14, 0x2006),
                     (0x36C20, 0x2005), (0x36DE0, 0x2000)):
        assert struct.unpack_from("<H", rom, at)[0] == want, f"{at:#x}"


def test_e05_defaults_survive_the_lock():
    # build order: code_kbddefault (pass 47) then code_kanaoff (pass 100). The lock must not
    # overwrite e05's alnum-default stores - they are what makes alnum the boot mode.
    rom = patched(KBDDEFAULT, KANAOFF)
    assert rom[0x366A4:0x366A6] == bytes.fromhex("0222")   # movs r2,#2 (table selector)
    assert rom[0x366B6:0x366B8] == bytes.fromhex("6284")   # strh r2,[r4],#0x22 default store
    assert rom[0x6FB6AC:0x6FB6B0] == bytes.fromhex("020005F5")  # e05 art-object 4th op


def test_no_kana_table_references_survive():
    rom = patched(KANAOFF)
    # hiragana 0x086880B4 and katakana 0x08688178 must be unreferenced; alnum 0x0868823C is
    # the only live composer table (the two repointed pools plus its original reference).
    assert refs(rom, 0x086880B4) == 0, "a hiragana table pointer survived"
    assert refs(rom, 0x08688178) == 0, "a katakana table pointer survived"
    assert refs(rom, 0x0868823C) == 3, "alnum table pointer count changed"