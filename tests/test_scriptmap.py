"""text/script.tsv must stay in sync with the build: every row's en_offset
must equal the pointer value stored at each of its ptr locations, and the
EN bytes at that offset must equal the `en` column. Regenerate with
`python3 -X utf8 tools/scriptmap.py` if this fails."""
import os
import re
import struct

import pytest

BUILD = "build/Hikaru no Go (English).gba"
TSV = "text/script.tsv"


if not os.path.exists(BUILD):
    pytest.skip("built ROM not present (run build.py; needs gitignored rom/)", allow_module_level=True)


def test_script_tsv_offsets_match_build():
    rom = open(BUILD, "rb").read()
    with open(TSV, encoding="utf-8") as f:
        rows = [ln.rstrip("\n").split("\t") for ln in f if ln.strip()]
    assert len(rows) > 3000
    for off, maxlen, jp, en, ptrs in rows:
        bo = int(off, 16)
        assert rom[bo:bo + len(en.encode("shift_jis")) + 1].split(b"\0")[0] == en.encode("shift_jis"), off
        for p in ptrs.split():
            val = struct.unpack_from("<I", rom, int(p, 16))[0]
            assert val - 0x08000000 == bo, (p, hex(val))


def test_unedited_script_insert_is_noop():
    import subprocess
    import sys
    out = "work/script_noop_check.gba"
    subprocess.run([sys.executable, "tools/text2.py", "insert", BUILD, TSV, out], check=True)
    assert open(out, "rb").read() == open(BUILD, "rb").read()
