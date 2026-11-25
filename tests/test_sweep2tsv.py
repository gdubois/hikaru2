"""sweep2tsv.py: mgba_sweep / sentinel log lines -> atlasmap TSV rows.

Both probes print the step width right-aligned ("+0x    20", "+0x  2000"), so the
row regex must accept the padding without swallowing a wider window (0x2000 is the
union of many tiles and must be skipped, not mapped to one cell)."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "..", "tools", "shared", "tools", "sweep2tsv.py")

LOG = (
    "0x3A9C80 +0x    20    10 px  bbox (217, 8, 222, 13)\n"
    "0x3A8000 +0x  2000   1906 px  bbox (160, 0, 240, 160)\n"
    "0x3853C0 +0x   200    63 px  bbox (1, 6, 239, 159)\n"
)


def rows():
    got = subprocess.run([sys.executable, TOOL], input=LOG, capture_output=True,
                         text=True, check=True)
    return got.stdout.split()


def test_one_row_per_0x20_window():
    assert rows() == ["%d" % (0x3A9C80 // 32), "3A9C80", "217", "8", "221", "12"]
