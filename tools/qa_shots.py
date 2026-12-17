#!/usr/bin/env python3
"""Drawn-text gate: shot every tour screen on the base JP ROM and the English
build, and report which screens our patches change at all. `jp_left.py` can only see
text in the text tables, so a screen whose two shots are identical still hides
Japanese drawn art - read the shot in that case.

Screen/route/frames come from `qa_tour.SCREENS` (the stable frames proven by the
contact-sheet tour), so both ROMs are always shot on the same real screen.

Every row (diff px + the bbox of the diff) is checked against the machine baseline
`tools/qa_baseline.tsv`: expected counts used to live only in pass-doc prose. Any
mismatch prints the baseline->run diff per row and exits 1.

    python3 tools/qa_shots.py                    # every tour screen, vs the baseline
    python3 tools/qa_shots.py options server     # a few by screen name
    python3 tools/qa_shots.py --update-baseline  # re-measure the full tour, rewrite the baseline
"""
import hashlib
import os
import re
import subprocess
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(TOOLS, "shared", "tools"))
import shotpair  # noqa: E402  (package: JP/EN zoom-pair stacks for DIFF rows)
ROOT = os.path.dirname(TOOLS)
JP = os.path.join(ROOT, "rom", "Hikaru no Go 2 (Japan).gba")
EN = os.path.join(ROOT, "build", "Hikaru no Go 2 (English).gba")
OUT = os.path.join(ROOT, "work", "qa", "shots")
BASE = os.path.join(TOOLS, "qa_baseline.tsv")
KANA = os.path.join(TOOLS, "qa_kana.tsv")
COLS = ("screen", "frame", "diff_px", "x0", "x1", "y0", "y1")


def sha1(path):
    return hashlib.sha1(open(path, "rb").read()).hexdigest()


def shot(rom, route, name, bound, out, pokes=()):
    """Shot the screen NAME (screenkey-resolved, not a pinned frame) up to BOUND.

    The resolver takes the shot at the first frame whose window hash equals the row's, so
    a frame-number drift between builds moves the shot instead of failing it. Returns the
    resolved frame, which is what the baseline's frame column records.
    """
    # one subprocess per row on purpose: a crashing mGBA boot costs one row, not the whole battery
    env = dict(os.environ, LD_PRELOAD=os.path.join(TOOLS, "mgba-build", "mgba-shim.so"))
    cmd = [sys.executable, os.path.join(TOOLS, "mgba_run.py"), rom,
           "--route", route, "--frames", str(bound + 1), "--shot", name,
           "--shot-out", OUT]
    for spec in pokes:
        cmd += ["--poke", spec]
    proc = subprocess.run(cmd, check=True, env=env, capture_output=True, text=True)
    hit = re.search(r"shot %s f=(\d+) ->" % re.escape(name), proc.stdout)
    if not hit:
        raise RuntimeError("%s never resolved: %s" % (name, proc.stdout.strip()[-300:]))
    f = int(hit.group(1))
    p = os.path.join(OUT, "%s_f%06d.png" % (name, f))  # the resolver names shots by screen
    os.replace(p, out)
    return f


def diff_stats(a, b):
    """Count the pixels where two shots differ, with the inclusive bbox around them."""
    d = (np.asarray(Image.open(a)) != np.asarray(Image.open(b))).any(axis=2)
    if not d.any():
        return dict(diff_px=0, x0=0, x1=0, y0=0, y1=0)
    ys, xs = np.nonzero(d)
    return dict(diff_px=int(d.sum()), x0=int(xs.min()), x1=int(xs.max()),
                y0=int(ys.min()), y1=int(ys.max()))


def fmt(row):
    return ("SAME" if not row["diff_px"] else
            "DIFF %6d px x[%d,%d] y[%d,%d]" % (row["diff_px"], row["x0"], row["x1"], row["y0"], row["y1"]))


def load_baseline(path=BASE):
    lines = [ln.split("\t") for ln in open(path).read().splitlines() if ln]
    assert lines and lines[0] == list(COLS), "%s: header must be %s" % (path, "\t".join(COLS))
    rows = []
    for ln in lines[1:]:
        assert len(ln) == len(COLS), "%s: row has %d cols, want %d: %r" % (path, len(ln), len(COLS), ln)
        rows.append(dict(zip(COLS, [ln[0]] + [int(v) for v in ln[1:]])))
    return rows


def save_baseline(rows, path=BASE):
    with open(path, "w") as fh:
        for cols in [[*COLS]] + [[r[c] for c in COLS] for r in rows]:
            fh.write("\t".join(str(c) for c in cols) + "\n")


def compare(rows, base):
    """One line per row that differs from the baseline (baseline -> run), plus new and
    missing screens; [] when every row matches."""
    want = {r["screen"]: r for r in base}
    out = []
    for r in rows:
        o = want.pop(r["screen"], None)
        if o is None:
            out.append("%-11s NEW      no baseline row; run now: %s" % (r["screen"], fmt(r)))
        elif any(r[c] != o[c] for c in COLS[1:]):
            out.append("%-11s BASELINE %s -> RUN %s" % (r["screen"], fmt(o), fmt(r)))
    for name, o in want.items():
        out.append("%-11s MISSING  baseline row %s was not shot by this run" % (name, fmt(o)))
    return out


def main():
    from qa_tour import tour  # the emulator runtime; import here so `import qa_shots` stays light for tests
    argv = sys.argv[1:]
    update = "--update-baseline" in argv
    only = [a for a in argv if not a.startswith("-")]
    if update and only:
        sys.exit("--update-baseline rewrites the whole baseline: run it over the full tour, not a subset")
    os.makedirs(OUT, exist_ok=True)
    start = {rom: sha1(rom) for rom in (JP, EN)}
    print("ROM sha1  jp %s\n          en %s" % (start[JP], start[EN]))
    rows = []
    for name, route, shots, pokes in tour(only or None):
        bound = shots[-1]
        a, b = os.path.join(OUT, name + "_jp.png"), os.path.join(OUT, name + "_en.png")
        f = shot(JP, route, name, bound, a, pokes)
        shot(EN, route, name, bound, b, pokes)
        row = dict(screen=name, frame=f, **diff_stats(a, b))
        rows.append(row)
        extra = ""
        if row["diff_px"]:  # adjudication pair: JP left, EN right, whole screen at x3
            pair = os.path.join(OUT, name + "_pair.png")
            shotpair.pair(a, b, pair, None, 3)
            extra = "  pair " + pair
        print("%-11s f=%-6d %s  %s%s" % (name, f, fmt(row), b, extra))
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
    # Drawn JP text is a build bug, not baseline drift, so the kana-ink hunt runs over the
    # shots this battery just wrote (pass 89). The SJIS-labelled kana windows are the signal -
    # the `*` shape pool collides with ordinary Latin and chrome tiles, so it stays a triage
    # tool. Even the labelled set collides on the EN name-entry keyboard (the templates are
    # 8x8 fragments of 12x12 glyphs), so the gate is the pinned per-shot hit count, exactly
    # like the pixel diffs above: a new shot, a vanished shot or a changed count fails.
    hunt = subprocess.run([sys.executable, "-X", "utf8", os.path.join(TOOLS, "kanahunt.py"),
                           "--only", "shot", "--labelled"], capture_output=True, text=True,
                          encoding="utf-8")
    run = dict((ln.split("\t")[1], int(ln.split("\t")[2]))
               for ln in hunt.stdout.splitlines() if ln.startswith("kana\t"))
    if not run:
        sys.exit("the kana hunt printed no counts:\n%s" % hunt.stdout[-500:])
    base = {}
    if os.path.exists(KANA):
        for ln in open(KANA, encoding="utf-8").read().splitlines():
            path, n = ln.split("\t")
            base[path] = int(n)
    if update or not base:
        open(KANA, "w", encoding="utf-8").write(
            "".join("%s\t%d\n" % kv for kv in sorted(run.items())))
        print("kana: %d shots pinned -> %s" % (len(run), KANA))
    else:
        bad = ["%s %s -> %d" % (p, base.get(p, "new"), run[p])
               for p in sorted(run) if base.get(p) != run[p]]
        bad += ["%s is no longer scanned" % p for p in sorted(base) if p not in run]
        if bad:
            for ln in hunt.stdout.splitlines():
                if ln.startswith("shot\t"):
                    print("  " + ln)
        for line in bad:
            print("KANA MISMATCH  %s" % line)
        if bad:
            sys.exit("%d kana-count mismatches vs %s" % (len(bad), KANA))
        print("kana: %d shots, counts match %s" % (len(run), KANA))
    if update:
        old = load_baseline() if os.path.exists(BASE) else []
        save_baseline(rows)
        for line in compare(rows, old):
            print("baseline %s" % line)
        print("baseline: %d rows written -> %s" % (len(rows), BASE))
    else:
        if not os.path.exists(BASE):
            sys.exit("no baseline at %s: run --update-baseline once the battery is green" % BASE)
        base = load_baseline()
        if only:  # a subset run never shots the other screens - compare the subset only
            base = [r for r in base if r["screen"] in only]
        bad = compare(rows, base)
        for line in bad:
            print("BASELINE MISMATCH  %s" % line)
        if bad:
            sys.exit("%d baseline mismatches vs %s" % (len(bad), BASE))
        print("baseline: %d/%d rows match %s" % (len(rows), len(rows), BASE))


if __name__ == "__main__":
    main()
