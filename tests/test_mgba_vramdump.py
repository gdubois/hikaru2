"""tools/mgba_run.py vramfull liveness (pass 130).

The vramfull region used to read mGBA's render-side native image, which is stale
mid-run: byte-identical at every frame until run end. The CPU-side read must
differ across mid-run frames on a screen that changes between them (the typed
name run on the entry pill), and must equal the real 0x18000 of VRAM.
"""
import os
import subprocess
import sys

import pytest

TOOLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools")
sys.path.insert(0, TOOLS)

ROM = os.path.join(TOOLS, "..", "build", "Hikaru no Go 2 (English).gba")
ROUTE = os.path.join(TOOLS, "routes", "name_entry_type.txt")


def _runtime():
    if not os.path.exists(ROM):
        pytest.skip("needs the built ROM (run build.py)", allow_module_level=True)
    shim = os.path.join(TOOLS, "mgba-build", "mgba-shim.so")
    if not os.path.exists(shim):
        pytest.skip("needs tools/mgba-build/mgba-shim.so (see tools/mgba_run.py)",
                    allow_module_level=True)


def test_vramfull_is_live_midrun(tmp_path):
    _runtime()
    a, b = tmp_path / "m1.bin", tmp_path / "m2.bin"
    r = subprocess.run(
        [sys.executable, "-X", "utf8", os.path.join(TOOLS, "mgba_run.py"), ROM,
         "--frames", "1400", "--route", ROUTE,
         "--ramdump", f"1200:vramfull={a}", "--ramdump", f"1400:vramfull={b}"],
        capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr
    da, db = a.read_bytes(), b.read_bytes()
    assert len(da) == len(db) == 0x20000
    # 1200 vs 1400 straddles the typing window; 1300-1400 is genuinely static VRAM
    # (idle post-typing), so those frames would pass even on a broken reader.
    assert da != db, "vramfull is stale mid-run: frames straddling typing must differ"
    assert any(da[i] != db[i] for i in range(0x400, 0x10000)), \
        "the live change must land in tiles or maps, not the zero tail"
