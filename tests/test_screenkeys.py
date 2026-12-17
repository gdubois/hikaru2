"""The screen table's data logic (CONTEXT.md: screenkey / screen table). Pure Python:
no emulator, no bindings - the resolver's scan loop is proven on-screen, not here."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
from screenkeys import load_screenkeys, parse_window, save_screenkey  # noqa: E402


def test_roundtrip_keeps_both_sides(tmp_path):
    path = str(tmp_path / "keys.tsv")
    save_screenkey("options", "jp", "aa" * 20, window="vramfull:0x0:0x800", path=path)
    save_screenkey("options", "en", "bb" * 20, path=path)
    save_screenkey("menu", "jp", "cc" * 20, window="oam:0x0:0x200", path=path)
    rows = load_screenkeys(path)
    assert rows["options"]["window"] == "vramfull:0x0:0x800"
    assert rows["options"]["hashes"] == {"jp": "aa" * 20, "en": "bb" * 20}
    assert rows["menu"]["hashes"]["en"] is None
    assert rows["menu"]["window"] == "oam:0x0:0x200"


def test_missing_file_is_empty_table(tmp_path):
    assert load_screenkeys(str(tmp_path / "nope.tsv")) == {}


def test_bad_header_rejected(tmp_path):
    path = tmp_path / "keys.tsv"
    path.write_text("screen\twindow\nx\tvramfull:0:4\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_screenkeys(str(path))


def test_window_without_spec_rejected(tmp_path):
    with pytest.raises(ValueError):
        save_screenkey("fresh", "jp", "aa" * 20, path=str(tmp_path / "k.tsv"))


def test_parse_window_hex_and_multi_region():
    assert parse_window("vramfull:0x0:0x800,oam:0x0:0x200") == [
        ("vramfull", 0, 0x800), ("oam", 0, 0x200)]
    assert parse_window("palette:0:64") == [("palette", 0, 64)]