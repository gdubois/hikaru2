"""Byte-level gate for the whole build: every change declared, no record overlaps, no
gfx run on a text string, all pointers decode. Skips without rom/ or a built ROM."""
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_build_audit():
    if not os.path.exists(os.path.join(ROOT, "rom", "Hikaru no Go (Japan).gba")):
        pytest.skip("base ROM not present (rom/ is gitignored)")
    if not os.path.exists(os.path.join(ROOT, "build", "Hikaru no Go (English).gba")):
        pytest.skip("built ROM not present (run build.py)")
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "audit.py")],
                       capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "findings: 0" in r.stdout, r.stdout
