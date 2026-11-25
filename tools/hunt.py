#!/usr/bin/env python3
"""hunt.py - which ROM bytes paint a given screen box? Bisection by mutation.

Two candidate sources, both answered by the same test ("does the box change?"):

  --offs FILE / (default) hikago.xml `pointer=` walk
      Blanks every English string the build's pointer tables reference with MARK.
      A hit means the box is drawn from that string; no hit means it is not text.
  --jpdiff BASE_ROM
      Candidates are the byte ranges where BASE_ROM (the JP base) differs from the
      built ROM, i.e. every effect of the text + gfx patch. A probe copies the JP
      bytes back over a subset, so a hit means that range paints the box - this
      covers graphics the pointer table cannot see.

    LD_PRELOAD=tools/mgba-build/mgba-shim.so python3 tools/hunt.py \
        "build/Hikaru no Go (English).gba" --route tools/routes/freeplay.txt \
        --frame 13400 --box 214,69,24,10 [--list] [--bisect] [--probe a,b] \
        [--jpdiff "rom/Hikaru no Go (Japan).gba"] [--marker X] [--out work/qa/hud]

One line per probe: "<n> candidates -> <box px> px in box, <frame px> whole frame".
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mgba_run as R  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("rom")
ap.add_argument("--route", required=True)
ap.add_argument("--frame", type=int, required=True)
ap.add_argument("--box", default="214,69,24,10")
ap.add_argument("--xml", default="docs/re/hikago/hikago.xml")
ap.add_argument("--offs", help="candidate string offsets, one hex per line")
ap.add_argument("--jpdiff", help="JP base ROM: candidates become the differing byte ranges")
ap.add_argument("--merge", type=int, default=16, help="gap (bytes) under which jpdiff runs merge")
ap.add_argument("--marker", default="X")
ap.add_argument("--text", help="with --probe: write this text (then NUL) at each start")
ap.add_argument("--bisect", action="store_true", help="binary-search to one candidate")
ap.add_argument("--list", action="store_true", help="print candidate offsets and exit")
ap.add_argument("--probe", help="patch exactly these offsets/starts (comma list of hex)")
ap.add_argument("--out", default="work/qa/hud")
a = ap.parse_args()

build = open(a.rom, "rb").read()
jpbase = open(a.jpdiff, "rb").read() if a.jpdiff else None
x0, y0, w, h = (int(v, 0) for v in a.box.split(","))


def candidates():
    """[(start, end)] for the chosen candidate source."""
    if jpbase is not None:
        runs = [i for i in range(len(build)) if build[i] != jpbase[i]]
        out, s, prev = [], runs[0], runs[0]
        for i in runs[1:]:
            if i - prev > a.merge:
                out.append((s, prev + 1))
                s = i
            prev = i
        out.append((s, prev + 1))
        return out
    if a.offs:
        offs = sorted({int(line, 16) for line in open(a.offs) if line.strip()})
    else:
        offs = set()
        for p in (int(m, 16) for m in re.findall(r'pointer="([0-9a-f]{6,})"',
                                                 open(a.xml, encoding="utf-8").read())):
            val = int.from_bytes(build[p:p + 4], "little")
            if 0x08000000 <= val < 0x08000000 + len(build) and build[val - 0x08000000]:
                offs.add(val - 0x08000000)
        offs = sorted(offs)
    out = []
    for off in offs:
        end = build.find(b"\0", off)
        if end > off:
            out.append((off, end))
    return out


def patch(subset):
    """Scratch ROM with each candidate range restored/blanked."""
    rom = bytearray(build)
    for s, e in subset:
        if a.text:
            rom[s:s + len(a.text)] = a.text.encode("shift_jis")
            rom[s + len(a.text)] = 0
        elif jpbase is not None:
            rom[s:e] = jpbase[s:e]
        else:
            rom[s:e] = a.marker.encode("shift_jis") * (e - s)
    path = os.path.join(a.out, "hunt_scratch.gba")
    open(path, "wb").write(bytes(rom))
    return path


def shot(path, name):
    """Route to FRAME; return (box pixels, whole-frame pixels, PNG path)."""
    core = R.mgba.core.load_path(path)
    fb = R.mgba.image.Image(*core.desired_video_dimensions())
    core.set_video_buffer(fb)
    core.reset()
    frame = 0
    for span, keys in R.plan_of(a.route):
        mask = 0
        for k in keys.split("|"):
            if k in R.KEYS:
                mask |= 1 << getattr(core, R.KEYS[k])
        for _ in range(span):
            core.set_keys(raw=mask)
            core.run_frame()
            frame += 1
            if frame == a.frame:
                img = fb.to_pil().convert("RGB")
                png = os.path.join(a.out, name)
                img.save(png)
                px = img.load()
                box = [px[x, y] for y in range(y0, y0 + h) for x in range(x0, x0 + w)]
                full = [px[x, y] for y in range(img.height) for x in range(img.width)]
                del core
                return box, full, png
        core.set_keys(raw=0)
    raise SystemExit(f"route ended before frame {a.frame}")


def diff(ref, got):
    return sum(1 for p, q in zip(ref, got) if p != q)


cands = candidates()
if a.list:
    print("\n".join("%x\t%x" % r for r in cands))
    print(f"{len(cands)} candidates", file=sys.stderr)
    raise SystemExit(0)

os.makedirs(a.out, exist_ok=True)
base_box, base_full, _ = shot(a.rom, "hunt_base.png")

if a.probe:
    want = {int(o, 16) for o in a.probe.split(",")}
    subset = [r for r in cands if r[0] in want]
    box, full, png = shot(patch(subset), "hunt_probe.png")
    print(f"probe {len(subset)} candidates -> box {diff(base_box, box)} px, "
          f"frame {diff(base_full, full)} px; {png}")
    raise SystemExit(0)

lo, hi, step = 0, len(cands), 0
while True:
    step += 1
    half = cands[lo:lo + (hi - lo) // 2]
    box, full, _ = shot(patch(half), f"hunt_probe{step}.png")
    db, df = diff(base_box, box), diff(base_full, full)
    print(f"probe {step}: [{lo}:{lo + len(half)}] = {len(half)} -> box {db} px, frame {df} px")
    if hi - lo == 1:
        break
    if db:
        hi = lo + len(half)
    else:
        lo += len(half)
own = cands[lo]
print("owner:", "%x-%x" % own)
box, full, png = shot(patch([own]), "hunt_owner.png")
print(f"single candidate %x-%x -> box {diff(base_box, box)} px, frame {diff(base_full, full)} px; {png}"
      % own)
