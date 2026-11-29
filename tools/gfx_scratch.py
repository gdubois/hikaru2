#!/usr/bin/env python3
"""Scratch English build for the file-select card proof (build.py's steps, OUT to work/gfx).

build.py is the coordinator's; a live subagent may not run it or write build/. This replays
its pipeline - textins overlay, then every `GFX_STAGES` TSV with the same drift assert - onto
a scratch image, reading the stage list out of build.py itself (tools/audit.py:gfx_stages) so
the order cannot drift. --en picks the overlay dir (a copy of text/EN with probe rows added).

    python3 -X utf8 work/gfx/fileselect/mken.py OUT.GBA [--en DIR]
"""
import argparse
import os
import subprocess
import sys

sys.path.insert(0, "tools")
from audit import gfx_stages  # noqa: E402

BASE = "rom/Hikaru no Go 2 (Japan).gba"

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--en", default="text/EN")
a = ap.parse_args()

out = a.out
os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
subprocess.run([sys.executable, "tools/textins.py", BASE, "--en", a.en, "--out", out],
               check=True, stdout=subprocess.DEVNULL)
rom = bytearray(open(out, "rb").read())
for stage in gfx_stages():
    for row in open(stage, encoding="utf-8"):
        if not row.strip() or row.startswith("#"):
            continue
        off, old, new = row.rstrip("\n").split("\t")
        off, old, new = int(off), bytes.fromhex(old), bytes.fromhex(new)
        assert len(new) == len(old), f"row would change length at {off:#x} ({stage})"
        at = rom[off:off + len(old)]
        assert at in (old, new), (f"stage drift at {off:#x}: ROM holds {at.hex()} "
                                  f"want {old.hex()} or {new.hex()} ({stage})")
        rom[off:off + len(new)] = new
open(out, "wb").write(rom)
print(f"wrote {out} ({len(rom)} bytes, overlay {a.en})")
