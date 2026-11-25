#!/usr/bin/env python3
"""scratch: layer isolation from a warped state (panel crop, one contact sheet)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
import mgba_run as R  # noqa: E402  (puts the built mgba module on sys.path)
import mgba.core  # noqa: E402
import mgba.image  # noqa: E402

ROM = "build/Hikaru no Go (English).gba"
STATE = "save_states/freeplay_side.raw.ss0"
core = mgba.core.load_path(ROM)
fb = mgba.image.Image(*core.desired_video_dimensions())
core.set_video_buffer(fb)
core.reset()
core.load_raw_state(open(STATE, "rb").read())
for _ in range(20):
    core.set_keys(raw=0)
    core.run_frame()
r = core._native.video.renderer
base = core.save_raw_state()
crop = (168, 60, 240, 160)
Z = 3


def shot(tag):
    im = fb.to_pil().convert("RGB").crop(crop)
    im = im.resize(((crop[2] - crop[0]) * Z, (crop[3] - crop[1]) * Z), Image.NEAREST)
    im.save("work/gfx/p52/scratch_%s.png" % tag)
    return im


def layers(bg, obj):
    for i in range(4):
        r.disableBG[i] = not bg[i]
    r.disableOBJ = not obj


imgs = []
for tag, bg, obj in (("all", [True] * 4, True), ("noOBJ", [True] * 4, False),
                     ("objonly", [False] * 4, True), ("bg0", [True, False, False, False], False),
                     ("bg1", [False, True, False, False], False), ("bg2", [False, False, True, False], False),
                     ("bg3", [False, False, False, True], False)):
    core.load_raw_state(base)
    layers(bg, obj)
    core.set_keys(raw=0)
    core.run_frame()
    imgs.append(shot(tag))
w = sum(i.width for i in imgs)
sheet = Image.new("RGB", (w, imgs[0].height), (0, 0, 0))
x = 0
for i in imgs:
    sheet.paste(i, (x, 0)); x += i.width
sheet.save("work/gfx/p52/scratch_layers.png")
print("wrote work/gfx/p52/scratch_layers.png (all | noOBJ | objonly | bg0 | bg1 | bg2 | bg3)")
