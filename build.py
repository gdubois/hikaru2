#!/usr/bin/env python3
"""Build the English patch for Hikaru no Go 2.

Phase 0/1: an identity build - the pinned base ROM copied to build/, so every QA shot,
smoke run and (later) BPS names an artifact that build.py produced, and a hand-poked ROM
shows up as an identity mismatch. Nothing is applied yet: this game has no upstream text
patch, so the text stages and graphics stages land here as they get written. The worked
version of this file - bps text patch, ordered gfx TSV stages, the write-range gate - is
../hikaru/build.py.
Usage: python -X utf8 build.py"""
import hashlib, os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
BASE = "rom/Hikaru no Go 2 (Japan).gba"
OUT = "build/Hikaru no Go 2 (English).gba"

subprocess.run([sys.executable, "tools/check_rom.py"], check=True)

# Drawn-label stages (tile-byte swaps in the base ROM), applied in order once they exist.
# `tools/audit.py` and `tests/test_stage_shape.py` read this tuple out of this file, so a new
# pass adds one line here and nowhere else; nothing is painted yet (Phase 1 has not run).
GFX_STAGES = ()

os.makedirs("build", exist_ok=True)
shutil.copyfile(BASE, OUT)

rom = open(OUT, "rb").read()
sha = hashlib.sha1(rom).hexdigest()
# The image's identity, so QA runs can prove which build they shot and reject an image that
# build.py never produced (a hand-poked or half-rebuilt one).
open(OUT + ".sha1", "w").write(sha + "\n")
print(f"{OUT}  sha1 {sha}  identity: base ROM copied, no stages applied yet")
