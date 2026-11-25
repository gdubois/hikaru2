#!/usr/bin/env python3
"""Drawn-text gate: shot every tour screen on the base JP ROM and the English
build, and report which screens our patches change at all. `jp_left.py` can only see
text in the text tables, so a screen whose two shots are identical still hides
Japanese drawn art - read the shot in that case.

Screen/route/frames come from `qa_tour.SCREENS` (the stable frames proven by the
contact-sheet tour), so both ROMs are always shot on the same real screen.

    python3 tools/qa_shots.py                    # every tour screen
    python3 tools/qa_shots.py options server    # a few by screen name
"""
import hashlib
import os
import subprocess
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from qa_tour import tour  # noqa: E402

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
JP = os.path.join(ROOT, "rom", "Hikaru no Go 2 (Japan).gba")
EN = os.path.join(ROOT, "build", "Hikaru no Go 2 (English).gba")
OUT = os.path.join(ROOT, "work", "qa", "shots")


def sha1(path):
    return hashlib.sha1(open(path, "rb").read()).hexdigest()


def shot(rom, route, f, out, pokes=()):
    env = dict(os.environ, LD_PRELOAD=os.path.join(TOOLS, "mgba-build", "mgba-shim.so"))
    cmd = [sys.executable, os.path.join(TOOLS, "mgba_run.py"), rom,
           "--route", route, "--frames", str(f + 1), "--shot", str(f),
           "--shot-out", OUT]
    for spec in pokes:
        cmd += ["--poke", spec]
    subprocess.run(cmd, check=True, env=env, stdout=subprocess.DEVNULL)
    p = os.path.join(OUT, "%s_f%06d.png" % ("".join(
        c if c.isalnum() else "_" for c in os.path.basename(rom)), f))
    os.replace(p, out)


def main():
    os.makedirs(OUT, exist_ok=True)
    start = {rom: sha1(rom) for rom in (JP, EN)}
    print("ROM sha1  jp %s\n          en %s" % (start[JP], start[EN]))
    for name, route, shots, pokes in tour(sys.argv[1:] or None):
        f = shots[-1]
        a, b = os.path.join(OUT, name + "_jp.png"), os.path.join(OUT, name + "_en.png")
        shot(JP, route, f, a, pokes)
        shot(EN, route, f, b, pokes)
        n = int((np.asarray(Image.open(a)) != np.asarray(Image.open(b))).any(axis=2).sum())
        print("%-11s f=%-6d %s  %s" % (name, f,
                                       "DIFF %6d px" % n if n else "SAME      ", b))
    # A rebuild under a running battery mixes two images into one set of rows: the counts then
    # look plausible and nobody notices. Fail loudly instead.
    for rom, s in start.items():
        if sha1(rom) != s:
            sys.exit("%s changed mid-run (%s -> %s): these rows mix two images, re-run"
                     % (rom, s[:12], sha1(rom)[:12]))
    side = EN + ".sha1"
    if os.path.exists(side) and open(side).read().strip() != start[EN]:
        sys.exit("%s is not the image build.py recorded in %s (%s): rebuild before reading "
                 "these rows" % (EN, side, open(side).read().strip()[:12]))


if __name__ == "__main__":
    main()
