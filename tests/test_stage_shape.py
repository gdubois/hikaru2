"""Stage shape, no ROM needed: every patches/*.tsv is a stage build.py applies, and every row is
`decimal_offset<TAB>hex<TAB>hex` with equal hex lengths.

gfx_stagescan.rows() skips a short row instead of failing it, and build.py notices a malformed row
only at build time - so a dropped tab could otherwise vanish from every gate and the stage would
just paint less than it claims.
"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
from audit import gfx_stages  # noqa: E402  (parses build.py's tuple; does not run the build)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEX = re.compile(r"[0-9a-fA-F]+\Z")


def rows():
    for path in sorted(glob.glob(os.path.join(ROOT, "patches", "*.tsv"))):
        with open(path, newline="", encoding="utf-8") as fh:
            for n, ln in enumerate(fh, 1):
                if ln.strip() and not ln.startswith("#"):
                    yield os.path.relpath(path, ROOT).replace(os.sep, "/"), n, ln


def test_every_stage_file_is_applied_by_build():
    found = sorted(os.path.relpath(p, ROOT).replace(os.sep, "/")
                   for p in glob.glob(os.path.join(ROOT, "patches", "*.tsv")))
    assert found == sorted(gfx_stages()), "a patches/*.tsv exists that build.py never applies"

def test_no_carriage_return_in_a_stage():
    assert [f"{p}:{n}" for p, n, ln in rows() if ln.endswith("\r\n")] == []


def test_rows_are_three_columns_of_matching_hex():
    bad = []
    for path, n, ln in rows():
        f = ln.rstrip("\n").split("\t")
        if (len(f) != 3 or not f[0].isdigit() or not HEX.match(f[1] or "-") or not HEX.match(f[2] or "-")
                or len(f[1]) != len(f[2]) or len(f[1]) % 2):
            bad.append("%s:%d %r" % (path, n, ln[:70]))
    assert bad == []
