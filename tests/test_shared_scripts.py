"""Run every script-style test in tools/shared/tools/tests as a subprocess.

The shared package's tests are main()-style scripts (no pytest fixtures);
pytest would import them and run nothing, so this is the gate that executes them."""
import glob
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SHARED = os.path.join(HERE, "..", "tools", "shared", "tools", "tests")


def test_shared_scripts():
    files = sorted(glob.glob(os.path.join(SHARED, "test_*.py")))
    assert files, "no shared tests found in %s" % SHARED
    for f in files:
        r = subprocess.run([sys.executable, "-X", "utf8", f],
                           capture_output=True, text=True)
        assert r.returncode == 0, "%s failed:\n%s\n%s" % (f, r.stdout, r.stderr)
