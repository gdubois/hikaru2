#!/usr/bin/env python3
"""Bisect the landing patch sites: which site diverges the stager?"""
import os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHIPPED = os.path.join(ROOT, "work", "p198", "shipped.gba")
WSL_REPO = "/mnt/d/ai_workbench/translate/hikaru2"

SITES = {
    "A": (0x42B42, "119d", "0025"),
    "B": (0x42B98, "1a785878000202439978d8780002014309040a431209187900071218",
          "9a78d87800020243197909040a4300bf00bf00bf00bf00bf00bf00bf"),
    "C": (0x42BB4, "1199", "0021"),
    "D": (0x42BD4, "119c", "0024"),
}


def build(keys, path):
    shutil.copyfile(SHIPPED, path)
    d = bytearray(open(path, "rb").read())
    for k in keys:
        off, cur, new = SITES[k]
        assert d[off:off + len(cur) // 2].hex() == cur, k
        d[off:off + len(new) // 2] = bytes.fromhex(new)
    open(path, "wb").write(d)


def trace(path, tag):
    cmd = ["wsl.exe", "-e", "bash", "-lc",
           "cd %s && python3 -X utf8 tools/glyphsrc.py %s --route tools/routes/name_entry_type.txt "
           "--frames 1300 --from 1100 --range 0x020329B8:0x80:4 --pc-only 8042C0A --max 2"
           % (WSL_REPO, path)]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=280)
    out = p.stdout
    n = [l for l in out.splitlines() if "detail block" in l]
    hits = [l for l in out.splitlines() if l.startswith("HIT")]
    print("== %s: %s | first hits: %s" % (tag, n[0] if n else out.strip()[-200:], hits[:1]))
    for l in out.splitlines():
        if l.startswith("      r0=") or l.startswith("      [sp+44]") or l.startswith("      [sp+50]"):
            print("   ", l)


if __name__ == "__main__":
    combos = sys.argv[1:] or ["B", "AB", "ABC", "ABCD"]
    for c in combos:
        path = os.path.join(ROOT, "work", "p198", "scratch_bis_%s.gba" % c)
        build(c, path)
        trace(path, c)