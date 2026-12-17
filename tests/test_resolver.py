"""tools/mgba_run.py screenkey resolver (pass 160).

The resolver scans frames until the screen's window hash holds and shoots there.
Two regressions it must catch: the digest comparison forgetting .hexdigest() (a
hash object never equals a hex string, so no screen ever resolves and the run
exits "screenkeys never held"), and the shot file being named after the screen,
not the ROM. The boot route's splash VRAM is static from early on, so the
resolved frame must land at or before the pinned stable frame, never past it.
"""
import os
import re
import subprocess
import sys

import pytest

TOOLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools")
sys.path.insert(0, TOOLS)

ROM = os.path.join(TOOLS, "..", "rom", "Hikaru no Go 2 (Japan).gba")
ROUTE = os.path.join(TOOLS, "routes", "boot.txt")
PINNED = 330  # the boot row's stable frame in qa_tour SCREENS


def _runtime():
    if os.name == "nt":
        pytest.skip("the mGBA shim is a Linux .so; run under WSL", allow_module_level=True)
    if not os.path.exists(ROM):
        pytest.skip("needs the base JP ROM (rom.sha1)", allow_module_level=True)
    shim = os.path.join(TOOLS, "mgba-build", "mgba-shim.so")
    if not os.path.exists(shim):
        pytest.skip("needs tools/mgba-build/mgba-shim.so (see tools/mgba_run.py)",
                    allow_module_level=True)


def test_resolver_shoots_by_name(tmp_path):
    _runtime()
    r = subprocess.run(
        [sys.executable, "-X", "utf8", os.path.join(TOOLS, "mgba_run.py"), ROM,
         "--frames", str(PINNED + 1), "--route", ROUTE,
         "--shot", "boot", "--shot-out", str(tmp_path)],
        capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr
    hit = re.search(r"shot boot f=(\d+) -> (\S+)", r.stdout)
    assert hit, "the resolver never held the boot screenkey:\n%s" % r.stdout[-400:]
    frame = int(hit.group(1))
    assert 1 <= frame <= PINNED, "resolved frame %d outside 1..%d" % (frame, PINNED)
    assert os.path.basename(hit.group(2)) == "boot_f%06d.png" % frame
    assert os.path.exists(hit.group(2))