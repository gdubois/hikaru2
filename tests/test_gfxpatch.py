"""The stage applier (tools/shared/tools/gfxpatch.py): every shipped graphics stage goes through it, so
the `old`-column drift check and the same-length rule are the real gates - ignore them and
a patch is applied against the wrong bytes while the build still looks fine."""
import glob
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "shared", "tools"))
import gfxpatch  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")


def stage_files():
    return sorted(glob.glob(os.path.join(ROOT, "patches", "gfx_*.tsv")))


def test_rows_skips_comments_and_blank_lines(tmp_path):
    t = str(tmp_path / "s.tsv")
    open(t, "w", encoding="utf-8").write("# header\n\n16\tab\tcd\n\n32\t00\tff\n")
    assert list(gfxpatch.rows(t)) == [(16, b"\xab", b"\xcd"), (32, b"\x00", b"\xff")]


def test_rows_rejects_bad_columns_and_lengths(tmp_path):
    for text in ("16\tab\tcd\textra\n", "16\tabcd\tcd\n"):
        t = str(tmp_path / "bad.tsv")
        open(t, "w", encoding="utf-8").write(text)
        with pytest.raises(SystemExit):
            list(gfxpatch.rows(t))


def test_patch_writes_the_new_bytes_and_refuses_drift(tmp_path):
    rom = tmp_path / "rom"
    rom.write_bytes(bytearray(b"\x00\xab\xcd\xef\x00\x00\x11\x22"))
    t = str(tmp_path / "ok.tsv")
    open(t, "w", encoding="utf-8").write("1\tabcdef00\t41424344\n")
    out = str(tmp_path / "out")
    gfxpatch.patch(str(rom), t, out)
    assert open(out, "rb").read() == b"\x00ABCD\x00\x11\x22"
    gfxpatch.patch(str(rom), t)  # in place
    assert rom.read_bytes() == b"\x00ABCD\x00\x11\x22"

    t = str(tmp_path / "drift.tsv")
    open(t, "w", encoding="utf-8").write("1\tffff\t41424344\n")
    with pytest.raises(SystemExit):
        gfxpatch.patch(str(rom), t, str(tmp_path / "other"))


def test_every_stage_file_is_wired_into_the_build():
    """A stage that exists in patches/ but is not in build.py's list ships nothing - that
    is how the plate repaint silently stopped being applied."""
    src = open(os.path.join(ROOT, "build.py"), encoding="utf-8").read()
    for path in stage_files():
        assert "patches/" + os.path.basename(path) in src, "%s not applied by build.py" % path


def test_no_stage_row_matches_neither_side_of_the_built_rom():
    """Every shipped stage row must describe the built ROM: the bytes there are either
    `old` (stage not applied) or `new` (applied). Neither means the row is stale, which
    is exactly what build.py's drift assert would fail on."""
    rom_path = os.path.join(ROOT, "build", "Hikaru no Go (English).gba")
    if not os.path.exists(rom_path):
        pytest.skip("needs the built ROM (python3 -X utf8 build.py)")
    rom = open(rom_path, "rb").read()
    checked = 0
    for path in stage_files():
        for off, old, new in gfxpatch.rows(path):
            checked += 1
            assert rom[off:off + len(old)] in (old, new), \
                "%s: offset %#x holds neither %s nor %s" % (
                    os.path.basename(path), off, old.hex(), new.hex())
    assert checked > 100, "stage tables went empty?"
