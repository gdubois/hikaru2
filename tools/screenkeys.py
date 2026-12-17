#!/usr/bin/env python3
"""The screen table: data logic only, no emulator bindings (CONTEXT.md: screenkey).

A screen's identity across builds is a hash of a declared VRAM/OAM window, stored per ROM
because the JP and EN pixels of one screen differ. Timing-agnostic: a frame-number drift
never invalidates a hash; only a deliberate pixel change does (then `mgba_run --repin`).
The resolver that scans frames lives in mgba_run.py; this module is its data side.
"""
from __future__ import annotations

import os

SCREENKEYS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "screenkeys.tsv")
COLS = ["screen", "window", "hash_jp", "hash_en"]


def load_screenkeys(path=SCREENKEYS):
    """screen name -> {"window": spec, "hashes": {"jp": hex|None, "en": hex|None}}."""
    rows: dict[str, dict] = {}
    if not os.path.exists(path):
        return rows
    lines = open(path, encoding="utf-8").read().splitlines()
    if lines and lines[0].split("\t") != COLS:
        raise ValueError("%s: header must be %s" % (path, "/".join(COLS)))
    for ln in lines[1:]:
        if not ln:
            continue
        screen, window, jp, en = ln.split("\t")
        rows[screen] = {"window": window,
                        "hashes": {"jp": None if jp == "-" else jp,
                                   "en": None if en == "-" else en}}
    return rows


def save_screenkey(screen: str, side: str, digest: str, window: str | None = None,
                  path=SCREENKEYS) -> None:
    """Write one side's hash into the table, creating or updating the row."""
    rows = load_screenkeys(path)
    row = rows.get(screen, {"window": window or "", "hashes": {"jp": None, "en": None}})
    if window:
        row["window"] = window
    if not row["window"]:
        raise ValueError("screen %s has no window spec (pass --window)" % screen)
    row["hashes"][side] = digest
    rows[screen] = row
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\t".join(COLS) + "\n")
        for name, r in rows.items():
            fh.write("%s\t%s\t%s\t%s\n" % (name, r["window"],
                                           r["hashes"]["jp"] or "-", r["hashes"]["en"] or "-"))


def parse_window(spec: str) -> list[tuple[str, int, int]]:
    """`region:off:len,...` -> [(region, off, len)]; off/len are dump indices (hex ok)."""
    out = []
    for part in spec.split(","):
        region, off, size = part.split(":")
        out.append((region, int(off, 0), int(size, 0)))
    return out