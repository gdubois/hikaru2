#!/usr/bin/env python3
"""LLM-vision non-regression gate, shooting half.

Shots every requested tour screen on the English build (screenkey-resolved,
same machinery as tools/qa_shots.py) into work/qa/vision/ and writes a
manifest the eval-kernel judge runs off. Judging lives in
work/vision_run.py (%load it in an eval cell; judge_batch is a kernel
namespace, not importable from plain Python).

python3 tools/vision_gate.py            # every tour screen
python3 tools/vision_gate.py options name_entry_typed rename_confirm
"""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from qa_shots import shot  # noqa: E402
from qa_tour import tour  # noqa: E402

EN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                  "build", "Hikaru no Go 2 (English).gba")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                   "work", "qa", "vision")


def main():
    only = sys.argv[1:] or None
    os.makedirs(OUT, exist_ok=True)
    with open(EN, "rb") as fh:
        build_sha = hashlib.sha1(fh.read()).hexdigest()
    manifest = {"build_sha1": build_sha, "screens": {}}
    for name, route, shots, pokes in tour(only):
        out = os.path.join(OUT, name + "_en.png")
        f = shot(EN, route, name, shots[-1], out, pokes)
        manifest["screens"][name] = {"shot": os.path.abspath(out), "frame": f,
                                     "route": route}
        print("%-20s f=%d -> %s" % (name, f, out))
    with open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=1)
    print("manifest: %d screens (build %s) -> %s" % (len(manifest["screens"]),
          build_sha[:12], os.path.join(OUT, "manifest.json")))


if __name__ == "__main__":
    main()
