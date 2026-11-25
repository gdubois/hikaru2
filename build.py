#!/usr/bin/env python3
"""Build the English patch for Hikaru no Go 2.

The base ROM is copied, then ordered gfx stage TSVs (tile-byte swaps, old/new hex rows with
a drift assert and a write-range gate) are applied. Text insertion (tools/textins.py) is not
wired in yet - it lands as a stage when the overlay finalizes. The worked version of this
file - bps text patch, more gfx stages - is ../hikaru/build.py.
Usage: python -X utf8 build.py"""
import hashlib, os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
BASE = "rom/Hikaru no Go 2 (Japan).gba"
OUT = "build/Hikaru no Go 2 (English).gba"

subprocess.run([sys.executable, "tools/check_rom.py"], check=True)

# Drawn-label stages (tile-byte swaps in the base ROM), applied in order.
# `tools/audit.py` and `tests/test_stage_shape.py` read this tuple out of this file, so a new
# pass adds one line here and nowhere else.
GFX_STAGES = ("patches/gfx_matchbars.tsv",)

os.makedirs("build", exist_ok=True)
shutil.copyfile(BASE, OUT)

rom = bytearray(open(OUT, "rb").read())
pre_gfx = bytes(rom)
allowed = bytearray(len(rom))


def apply_tsv(path):
    for row in open(path, encoding="utf-8"):
        if not row.strip() or row.startswith("#"):
            continue
        off, old, new = row.rstrip("\n").split("\t")
        off, old, new = int(off), bytes.fromhex(old), bytes.fromhex(new)
        assert len(new) == len(old), f"gfx row would change ROM size at {off:#x}"
        assert rom[off:off + len(old)] == old, f"gfx label drift at {off:#x}"
        rom[off:off + len(new)] = new
        allowed[off:off + len(new)] = b"\1" * len(new)


for stage in GFX_STAGES:
    apply_tsv(stage)
# Every byte the gfx stages changed must sit inside a declared run: this catches a
# row whose offset is wrong but whose old bytes happen to match somewhere else.
for off, (a, b) in enumerate(zip(pre_gfx, rom)):
    assert a == b or allowed[off], "gfx write outside declared runs at 0x%X" % off
open(OUT, "wb").write(rom)

sha = hashlib.sha1(open(OUT, "rb").read()).hexdigest()
# The image's identity, so QA runs can prove which QA run shot which build.
open(OUT + ".sha1", "w").write(sha + "\n")
print(f"{OUT}  sha1 {sha}  stages: {len(GFX_STAGES)} gfx")
