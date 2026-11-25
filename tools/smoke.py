#!/usr/bin/env python3
"""Boot a ROM in Mesen and smoke-test it: the skill's emu.py with this repo's environment filled in.

    python3 tools/smoke.py [ROM]      # default build/Hikaru no Go 2 (English).gba

Mesen needs `DOTNET_ROOT` to point at the vendored runtime (tools/dotnet) or it dies on startup;
this sets it, so the requirement cannot be forgotten per call.
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from skill import SCRIPTS  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT = os.path.join(ROOT, "build", "Hikaru no Go 2 (English).gba")
rom = next((a for a in sys.argv[1:] if not a.startswith("-")), DEFAULT)
dotnet = os.path.join(ROOT, "tools", "dotnet")
env = dict(os.environ, DOTNET_ROOT=dotnet) if os.path.isdir(dotnet) else os.environ
sys.exit(subprocess.run(
    [sys.executable, os.path.join(SCRIPTS, "emu.py"), rom,
     "--out", os.path.join(ROOT, "work", "qa", "smoke"),
     "--route", os.path.join(ROOT, "tools", "routes", "boot.txt"), "--smoke"],
    cwd=ROOT, env=env).returncode)
