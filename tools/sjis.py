#!/usr/bin/env python3
"""sjis.py - the ROM's Shift-JIS string tables (the game's second text system).

v0.3 translated the 2-byte-code dialogue strings (docs/re/hikago/hikago.xml) but only
part of the Shift-JIS tables, which hold UI labels and printf-style messages
("%d目", "通信対局"). Anything still Japanese here is text work, not graphics work.

    python3 -X utf8 tools/sjis.py list ROM [--lo 0 --hi 0x800000] [--jp]
    python3 -X utf8 tools/sjis.py find ROM 語            # search decoded strings
    python3 -X utf8 tools/sjis.py left JP_ROM OTHER_ROM   # JP strings OTHER leaves alone

Strings are NUL-terminated byte runs that decode as Shift-Jis and contain at least one
CJK char (or, with --jp off, ASCII words of length >= 4 too).
"""
import argparse, sys

def strings(data, lo=0, hi=None, jp_only=True):
    hi = hi or len(data)
    out, i = [], lo
    while i < hi:
        if data[i] == 0:
            i += 1
            continue
        j = data.index(0, i, hi) if 0 in data[i:hi] else hi
        raw = data[i:j]
        if len(raw) >= 2:
            try:
                t = raw.decode("shift_jis")
            except UnicodeDecodeError:
                t = None
            # Kana is the reliable signal: code bytes fake single kanji (0x82xx pairs)
            # far more often than they fake a kana sequence.
            if t and (any(0x3041 <= ord(c) <= 0x30ff for c in t)
                      or sum(0x4e00 <= ord(c) <= 0x9fff for c in t) >= 2):
                out.append((i, t))
            elif t and not jp_only and sum(c.isalpha() for c in t) >= 4:
                out.append((i, t))
        i = j + 1
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["list", "find", "left"])
    ap.add_argument("rom")
    ap.add_argument("arg", nargs="?")
    ap.add_argument("--lo", default="0")
    ap.add_argument("--hi", default="0x800000")
    ap.add_argument("--jp", action="store_true")
    a = ap.parse_args()
    data = open(a.rom, "rb").read()
    if a.cmd == "left":
        other = open(a.arg, "rb").read()
        mine = dict(strings(data, jp_only=True))
        hits = [(o, t) for o, t in strings(other, jp_only=True) if mine.get(o) == t]
        print(f"{len(hits)} Japanese strings {a.arg} leaves untouched")
        for o, t in hits:
            print(f"  {o:06X} {t}")
        return
    rows = strings(data, int(a.lo, 0), int(a.hi, 0), jp_only=not a.jp)
    if a.cmd == "find":
        rows = [(o, t) for o, t in rows if a.arg in t]
    for o, t in rows:
        print(f"{o:06X} {t}")
    print(f"# {len(rows)} strings", file=sys.stderr)

if __name__ == "__main__":
    main()
