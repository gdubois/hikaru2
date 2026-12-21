#!/usr/bin/env python3
"""Game-2 driver for the shared kana ink hunt: builds the template map from this
cart's geometry, then runs both modes over the battery, the state screenshots and
the ROMs. Nothing here is generic - every address is AKEJ's.

  python3 tools/kanahunt.py                    # everything
  python3 tools/kanahunt.py --only shot        # one mode
  python3 tools/kanahunt.py --shots a.png --roms b.gba

Template sets
  A  the name-entry keyboard panel. Three u16 tables (hiragana 0x6880B4, katakana
     0x688178, alphanumeric 0x68823C) hold 97 SJIS codes each, row-major over a
     15 x 7 cell grid (origin 8,42, pitch 16 x 14); 0x8140 = empty cell. The grid
     order was read off work/qa/shots/name_entry_jp.png and matches cell for cell,
     blanks included - the only SJIS -> index table game 2 has. Each glyph's 8x8
     window (snapped to the screen 8 px grid) is the template, so it is a fragment
     of a ~12 x 12 glyph: exact matching only, by design.
  B  the kana-carrying HG04 art records pass 60 verified (docs/re/graphics.md):
     every tile of their payloads, labelled `*` because a record is a per-carrier
     fragment pool with no SJIS table. HG05 tab strips (0x829D50, 0x82ABB0) are
     not here: that family does not parse, so its tiles are not addressable.

The rom half also scans, record by record, the hg04 payloads the shipped EN build
repaints (measured 2026-11-29 by comparing every record JP vs EN) - the only places a
JP glyph bitmap can survive the patch. Shortcut: that list is a transcription; a pass
that changes the repaint set re-measures it with the one-liner in docs/re/kana-atlas.md.
"""
import argparse, os, struct, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KANA_INK = os.path.join(ROOT, "tools", "shared", "tools", "kana_ink.py")
JP = os.path.join(ROOT, "rom", "Hikaru no Go 2 (Japan).gba")
EN = os.path.join(ROOT, "build", "Hikaru no Go 2 (English).gba")
OUT = os.path.join(ROOT, "work", "gfx", "p86")
MAP = os.path.join(OUT, "kanamap.tsv")
PANEL = os.path.relpath(os.path.join(ROOT, "work", "qa", "shots", "name_entry_jp.png"), ROOT)

GRID = (8, 42, 16, 14, 15, 7)                       # origin x,y; pitch x,y; cols, rows
TABLES = (0x6880B4, 0x688178, 0x68823C)             # kana, katakana, alphanumeric
RECORDS = (                                         # HG04, bpp 8, payload = header + 16
    (0xEEEA54, "title attract card, JP rows"),
    (0x815DD0, "course-select panel kanji strip"),
    (0x817F60, "course-select panel kanji strip"),
    (0x81C130, "freeplay rules/support panel kanji strip"),
    (0x81FC80, "name-entry keyboard panel art"),
)

def span(rom, off):
    """(payload start, end) of the HG04 record whose header sits at `off`."""
    n = struct.unpack_from("<H", rom, off + 4)[0]
    return off + 16, off + 16 + n * (32 if rom[off + 8] == 4 else 64)


EN_REPAINT = (                                      # hg04 payloads that differ JP vs EN
    0x813AF0, 0x8259F4, 0x825C98, 0x8264FC, 0x826DE0, 0x83CF7C, 0x86661C, 0x866D00,
    0x99F950, 0x9AFA94, 0xE8CE78, 0xE8D11C, 0xE8D8C0, 0xE8E0A4, 0xE8E988, 0xE8F12C,
    0xE8F990, 0xEAE5B0, 0xEC6FD0, 0xEDC990, 0xEDE0E8, 0xEE124C,
)


def map_rows(rom):
    rows, seen = [], set()
    for off in TABLES:
        for i in range(GRID[4] * GRID[5]):
            v = struct.unpack_from("<H", rom, off + 2 * i)[0]
            if v in (0, 0x8140):                    # end marker / empty cell
                continue
            code = f"{((v & 0xFF) << 8) | (v >> 8):04X}"
            if code in seen:
                continue
            seen.add(code)
            x = (GRID[0] + GRID[2] * (i % GRID[4])) & ~7
            y = (GRID[1] + GRID[3] * (i // GRID[4])) & ~7
            rows.append(f"{code}\tshot\t{PANEL}:{x},{y}")
    for off, _what in RECORDS:
        lo, hi = span(rom, off)
        rows += [f"*\trom\t0x{lo + 64 * t:06x}" for t in range((hi - lo) // 64)]
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=("shot", "rom"))
    ap.add_argument("--classes", default="4")      # shot: 3 matches 2-class screen chrome
    ap.add_argument("--rom-classes", default="3")  # rom: 3 finds the whole-glyph pool tiles
    ap.add_argument("--shots", nargs="*")
    ap.add_argument("--labelled", action="store_true",
                    help="drop the `*` shape pool: only SJIS-labelled kana windows "
                         "(the pool collides with ordinary Latin/chrome tiles, so it is a "
                         "triage tool, not a gate)")
    a = ap.parse_args()
    rom = open(JP, "rb").read()
    rows = map_rows(rom)
    if a.labelled:
        rows = [r for r in rows if not r.startswith("*")]
    open(MAP, "w", encoding="utf-8").write("\n".join(rows) + "\n")
    print(f"map: {MAP}  {len(rows)} templates "
          f"({sum(1 for r in rows if r[0] != '*')} SJIS-labelled)")

    shots = a.shots
    if shots is None:
        shots = sorted(f"work/qa/shots/{f}" for f in os.listdir(os.path.join(ROOT, "work/qa/shots"))
                       if f.endswith("_en.png"))
        # The user's own states: work/qa/ss0 PNGs (skip the x2 upscales, they break the 8 px
        # tile grid) and build/*.ss0 quick-saves, which are PNGs with the state after IEND.
        shots += sorted(f"work/qa/ss0/{f}" for f in os.listdir(os.path.join(ROOT, "work/qa/ss0"))
                        if f.endswith(".png") and "_x2" not in f)
        shots += sorted(f"build/{f}" for f in os.listdir(os.path.join(ROOT, "build"))
                        if f.endswith(".ss0"))
    counts = {}
    for mode in (("shot", "rom") if a.only is None else (a.only,)):
        cls = a.classes if mode == "shot" else a.rom_classes
        if mode == "shot":
            jobs = [(s, []) for s in shots]
        else:
            jobs = [(r, []) for r in (a.roms or [JP, EN])]
            jobs += [(EN, ["--lo", hex(lo), "--hi", hex(hi)])
                     for off in EN_REPAINT for lo, hi in [span(rom, off)]]
        for target, extra in jobs:
            cmd = [sys.executable, "-X", "utf8", KANA_INK, mode, JP, "--map", MAP,
                   "--classes", cls, "--fmt", "raw8", *extra, target]
            print("\n$ " + " ".join(cmd[3:]))
            out = subprocess.run(cmd, cwd=ROOT, check=False, capture_output=True,
                                 text=True, encoding="utf-8").stdout
            print(out.rstrip())
            if mode == "shot":
                # one machine-readable row per shot; `qa_shots.py` pins these counts, because
                # the EN name-entry keyboard legitimately collides with kana fragments and a
                # blanket zero gate cannot say that - a *changed* count can.
                # A user .ss0 that is not a PNG (foreign savestate) makes kana_ink die
                # before "hits:" - skip it loudly; the tour _en.png rows are the gate.
                if "hits:" not in out:
                    print("WARN: skipping %s - kana_ink produced no hits line" % target,
                          file=sys.stderr)
                    continue
                counts[os.path.relpath(target, ROOT)] = int(out.rsplit("hits:", 1)[1])
    for path, n in sorted(counts.items()):
        print("kana\t%s\t%d" % (path, n))


if __name__ == "__main__":
    main()
