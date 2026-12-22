#!/usr/bin/env python3
"""Build the English patch for Hikaru no Go 2.

The base ROM is copied, the English text overlay (tools/textins.py over text/EN/slots.tsv:
cp932 strings in the zero tail + slot repoints) is applied, then ordered gfx stage TSVs
(tile-byte swaps, old/new hex rows with a drift assert and a write-range gate). The worked
version of this file - bps text patch, more gfx stages - is ../hikaru/build.py.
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
GFX_STAGES = ("patches/gfx_matchbars.tsv", "patches/gfx_menu_bars.tsv",
              "patches/gfx_entry_bars.tsv", "patches/gfx_mgmt_bars.tsv",
              "patches/gfx_options_bars.tsv", "patches/gfx_title_banners.tsv",
              "patches/gfx_options_banner.tsv", "patches/gfx_options_header.tsv",
              "patches/gfx_rankrec_panel.tsv",
              "patches/gfx_nameentry_pills.tsv", "patches/gfx_nameentry_gender.tsv",
              "patches/gfx_nameentry_pillwalk.tsv",
              "patches/gfx_nameatlas_w.tsv",
              "patches/gfx_collection_banners.tsv", "patches/gfx_survival_points.tsv",
              "patches/gfx_collection_objs.tsv", "patches/gfx_campaign_titles.tsv",
              "patches/gfx_campaign_cards.tsv",
              "patches/gfx_freeplay_bars.tsv", "patches/gfx_freeplay_words.tsv",
              "patches/gfx_freeplay_bands.tsv", "patches/gfx_fileselect_badge.tsv",
              "patches/gfx_newbadge.tsv",
              "patches/gfx_rules_values.tsv",
              "patches/gfx_vscounters.tsv",
              "patches/gfx_matchpill.tsv",
              "patches/gfx_collection_tabs.tsv",
              "patches/gfx_mode_cards.tsv",
              "patches/code_rankname.tsv",
              "patches/code_namechain.tsv",
              "patches/code_cardname.tsv",
              "patches/code_honorific.tsv",
              "patches/code_kbddefault.tsv",
              "patches/code_storypaging.tsv",
              "patches/code_kanaoff.tsv",
              "patches/code_namedouble.tsv",
              "patches/code_namefield.tsv",
              "patches/code_queuehook.tsv",
              "patches/code_nameguard.tsv",
              "patches/code_namepitch.tsv",
              "patches/code_pillnarrow.tsv",
              "patches/code_circletrack.tsv",
              "patches/code_pillunshear.tsv",
              "patches/code_drawerfix.tsv",
              "patches/code_footeradvance.tsv")

os.makedirs("build", exist_ok=True)
shutil.copyfile(BASE, OUT)
# English text: slot-keyed overlay (text/EN/slots.tsv) - cp932+NUL strings placed in the
# 0xFB4488 tail, slot u32s repointed; nothing shifts, so gfx stage offsets stay base-ROM.
subprocess.run([sys.executable, "tools/textins.py", OUT, "--en", "text/EN", "--out", OUT],
               stdout=subprocess.DEVNULL, check=True)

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
