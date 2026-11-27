"""mgba_run.py --save-state / --state round trip.

Cold-boot to f600 and snapshot; boot again, warp into the snapshot, run one frame.
The WRAM of that resumed frame must be byte-identical to a cold run's f601 -
the emulator is deterministic, so any state round-trip gap (lost timers, DMA
latches) shows as a diff. Proves the warp actually restores the machine, not
just a plausible screen."""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROM = os.path.join(ROOT, "rom", "Hikaru no Go 2 (Japan).gba")
TOOL = os.path.join(ROOT, "tools", "mgba_run.py")


def _run(*args):
    r = subprocess.run([sys.executable, "-X", "utf8", TOOL] + list(args),
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout


def test_state_roundtrip_matches_cold(tmp_path):
    state = str(tmp_path / "f600.state")
    cold = str(tmp_path / "cold.bin")
    warm = str(tmp_path / "warm.bin")
    _run(ROM, "--frames", "600", "--save-state", state)
    _run(ROM, "--frames", "601", "--ramdump", "601:wram=" + cold)
    _run(ROM, "--state", state, "--frames", "1", "--ramdump", "1:wram=" + warm)
    a, b = open(cold, "rb").read(), open(warm, "rb").read()
    assert len(a) == len(b)
    assert a == b, "%d/%d bytes differ" % (sum(x != y for x, y in zip(a, b)), len(a))
