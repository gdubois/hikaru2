"""Round-trip gate for the untranslated-text tools: extract from the built ROM,
re-insert with en=jp, result must be byte-identical. Skips without rom/."""
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILT = os.path.join(ROOT, "build", "Hikaru no Go (English).gba")


def test_text2_roundtrip(tmp_path):
    if not os.path.exists(BUILT):
        pytest.skip("built ROM not present (run build.py; needs gitignored rom/)")
    ptrs = os.path.join(ROOT, "text", "jp_ptrs2.txt")
    assert os.path.exists(ptrs)
    tsv = tmp_path / "t.tsv"
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "text2.py"),
                        "extract", BUILT, str(ptrs), str(tsv)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    rows = [ln.split("\t") for ln in tsv.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(rows) > 50, f"only {len(rows)} rows extracted"
    assert all(len(p) == 5 for p in rows)
    tsv.write_text("\n".join("\t".join(p[:3] + [p[2], p[4]]) for p in rows) + "\n", encoding="utf-8")
    out = tmp_path / "t.gba"
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "text2.py"),
                        "insert", BUILT, str(tsv), str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert out.read_bytes() == open(BUILT, "rb").read()


def test_text2_rejects_overflow(tmp_path):
    if not os.path.exists(BUILT):
        pytest.skip("built ROM not present")
    tsv = tmp_path / "t.tsv"
    # an entry deliberately longer than the 8-byte record at 0x6716c
    tsv.write_text("0x06716c\t8\tX\t" + "Y" * 40 + "\t\n", encoding="utf-8")
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "text2.py"),
                        "insert", BUILT, str(tsv), str(tmp_path / "o.gba")],
                       capture_output=True, text=True)
    assert r.returncode != 0 and "needs 41B, only 8B" in r.stderr + r.stdout


def test_text2_stages_chain(tmp_path):
    """build.py runs two insert stages over the same ROM: the second must chain past the
    first's overflow strings - a fixed free-area floor let it write on top of them."""
    import struct

    rom = bytearray(b"\0" * 0x7FC800)
    rom[0x1000:0x1005] = b"AAAAA"
    rom[0x1100:0x1105] = b"BBBBB"
    struct.pack_into("<I", rom, 0x200, 0x08001000)
    struct.pack_into("<I", rom, 0x204, 0x08001100)
    src = tmp_path / "src.gba"
    src.write_bytes(bytes(rom))
    rows = (("a.tsv", "0x001000\t8\tAAAAA\t" + "A" * 40 + "\t0x200\n", "A" * 40, 0x200),
            ("b.tsv", "0x001100\t8\tBBBBB\t" + "B" * 40 + "\t0x204\n", "B" * 40, 0x204))
    for name, row, en, slot in rows:
        tsv = tmp_path / name
        tsv.write_text(row, encoding="utf-8")
        out = tmp_path / name.replace(".tsv", ".gba")
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "text2.py"),
                            "insert", str(src), str(tsv), str(out)], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        src = out
    rom = src.read_bytes()
    for _name, _row, en, slot in rows:
        tgt = int.from_bytes(rom[slot:slot + 4], "little") - 0x08000000
        got = rom[tgt:rom.index(b"\0", tgt)].decode("ascii")
        assert got == en, "%s -> %s: %r != %r" % (hex(slot), hex(tgt), got, en)
