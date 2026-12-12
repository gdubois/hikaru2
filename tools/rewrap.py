#!/usr/bin/env python3
"""Re-wrap problem-region English text to fit the 22-cell / 3-line bubble.

enwidth.py AUDITS widths and line counts; this tool FIXES the violations in
text/EN/slots.tsv by re-flowing each offending string as ONE stream at word
boundaries.  The English line count is its own, not the Japanese one -
mirroring the Japanese line breaks is what caused overflows and premature
line-wraps in the first place.  Breaks prefer the author's ↓ line ends and
sentence ends, and fill each line.  A string that cannot fit the bubble at
all is reported for manual rephrasing - the tool never guesses a
meaning-changing cut.

Bubble geometry (enwidth.py): the problem-course bubble is BUDGET=22
half-width cells per line and at most MAXLINES=3 lines.  Widths are
measured with enwidth.cols (cp932 + the 12-column player-name token), so a
re-wrapped line is guaranteed to fit what the engine draws.

Categories per slot:
  ok       - already fits (every line <= BUDGET cells, <= MAXLINES lines).
             Left untouched.
  reflow   - re-wrapped to fit; <= MAXLINES lines after re-flow.  Auto-fixed.
  rephrase - even a full re-flow needs more than MAXLINES lines.  Reported,
             not fixed.

Usage:
  python3 -X utf8 tools/rewrap.py --report          # dry run, print the plan
  python3 -X utf8 tools/rewrap.py --apply           # rewrite the fixed slots
  python3 -X utf8 tools/rewrap.py --report --popup  # also list popup-clip risks
"""
import sys
import os
import argparse

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import enwidth as E
from slots import read_slots

BREAK = E.BREAK          # ↓  (U+2193) line-break marker
BUDGET = 22              # half-width cells per bubble line
MAXLINES = 3             # bubble height in lines
LO, HI = 0x7808E0, 0x7A5843   # problem region (enwidth.PROBLEM_LO/HI)
SENT_END = ".!?"         # a break after these reads naturally

SLOTS = os.path.join(TOOLS, os.pardir, "text", "EN", "slots.tsv")


def _words(seg):
    """Split one ↓-segment into whitespace-separated words."""
    return seg.split(" ")


def _pref(word):
    """True when breaking AFTER this word reads naturally (sentence end)."""
    return word[-1:] in SENT_END


def dp_wrap(words, budget, pref):
    """Minimum-line word wrap of `words` into lines of <= budget cells.

    Minimises (line count, awkward breaks), where an awkward break is one that
    is not after a sentence-ender.  Returns a list of line strings, or None when
    a single word is wider than `budget` (unfixable without rephrasing).
    """
    n = len(words)
    if n == 0:
        return [""]
    W = [E.cols(w) for w in words]
    pre = [0] * (n + 1)
    for i, w in enumerate(W):
        pre[i + 1] = pre[i] + w
    INF = 10 ** 9
    f_lines = [0] * (n + 1)
    f_cost = [0] * (n + 1)
    nxt = [-1] * (n + 1)
    for i in range(n - 1, -1, -1):
        bl = bc = INF
        bj = -1
        blw = -1
        j = i
        while j < n:
            lw = (pre[j + 1] - pre[i]) + (j - i)   # + one space between words
            if lw > budget:
                break                               # wider only from here on
            add = 0 if (j == n - 1 or pref[j]) else 1
            lines = 1 + f_lines[j + 1]
            cost = add + f_cost[j + 1]
            # minimize lines, then bad-break cost, then fill the line (greedy)
            if (lines, cost) < (bl, bc) or ((lines, cost) == (bl, bc) and lw > blw):
                bl, bc, bj, blw = lines, cost, j, lw
            j += 1
        if bj < 0:
            f_lines[i] = f_cost[i] = INF
            nxt[i] = -1
        else:
            f_lines[i], f_cost[i], nxt[i] = bl, bc, bj + 1
    if f_lines[0] >= INF:
        return None
    lines, i = [], 0
    while i < n:
        lines.append(" ".join(words[i:nxt[i]]))
        i = nxt[i]
    return lines


def rewrap(text):
    """Return (category, new_text_or_None) for one slot string.

    category in {reflow, rephrase, ok}.  A slot that already fits (every
    line <= BUDGET cells and at most MAXLINES lines) is "ok" and left alone.
    Otherwise the whole string is re-flowed as one stream at word boundaries -
    the English line count is its own, NOT the Japanese one - preferring the
    author's line ends and sentence ends as break points and filling each line.
    If even a full reflow needs more than MAXLINES lines it is "rephrase":
    the tool reports it and never guesses a meaning-changing cut.
    """
    segs = text.split(BREAK)
    if len(segs) <= MAXLINES and all(E.cols(s) <= BUDGET for s in segs):
        return ("ok", None)

    words, pref = [], []
    nseg = len(segs)
    for si, seg in enumerate(segs):
        ws = _words(seg)
        words.extend(ws)
        for k, w in enumerate(ws):
            # prefer breaking after a sentence-ender or at the author's line end
            pref.append(_pref(w) or (k == len(ws) - 1 and si != nseg - 1))
    rl = dp_wrap(words, BUDGET, pref)
    if rl is not None and len(rl) <= MAXLINES:
        new = BREAK.join(rl)
        return ("reflow", new if new != text else None)
    return ("rephrase", None)


def is_problem(slot):
    return LO <= slot <= HI


def collect(path):
    """Return (slot, text) pairs for problem-region slots, in file order."""
    out = []
    for slot, text in read_slots(path):
        if is_problem(slot):
            out.append((slot, text))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--report", action="store_true", help="dry run (default)")
    ap.add_argument("--apply", action="store_true", help="rewrite fixed slots")
    ap.add_argument("--popup", action="store_true",
                    help="also list single-segment popup-clip risks (>19 cells)")
    args = ap.parse_args()

    path = os.path.normpath(SLOTS)
    rows = collect(path)
    cats = {"reflow": [], "rephrase": [], "ok": 0}
    for slot, text in rows:
        cat, new = rewrap(text)
        if cat == "ok" or new is None and cat == "reflow":
            cats["ok"] += 1
        else:
            cats[cat].append((slot, text, new))

    print("problem-region slots: %d   ok: %d" % (len(rows), cats["ok"]))
    print("reflow (re-wrapped to fit): %d" % len(cats["reflow"]))
    print("rephrase (manual, will NOT be auto-fixed): %d" % len(cats["rephrase"]))

    if args.popup:
        risks = [(s, t) for s, t in rows
                 if BREAK not in t and E.cols(t) > 19]
        uniq = sorted(set(t for _, t in risks))
        print("\npopup-clip risk (single-segment >19 cells): %d slots, %d unique"
              % (len(risks), len(uniq)))
        for t in uniq:
            s = [s for s, tt in risks if tt == t][0]
            print("  %2d 0x%06X %r" % (E.cols(t), s, t))

    print("\n=== reflow sample (first 16) ===")
    for slot, text, new in cats["reflow"][:16]:
        print("0x%06X  old: %r" % (slot, text))
        print("          new: %r" % new)

    print("\n=== rephrase (all, manual work) ===")
    for slot, text, _ in cats["rephrase"]:
        print("0x%06X  %r" % (slot, text))

    if args.apply:
        fixes = {slot: new for slot, text, new in cats["reflow"]}
        apply_fixes(path, fixes)
        print("\napplied %d fixes" % len(fixes))


def apply_fixes(path, fixes):
    """Rewrite only the changed slot lines, preserving comments and encoding."""
    with open(path, encoding="utf-8", newline="") as fh:
        lines = fh.read().split("\n")
    changed = 0
    for i, line in enumerate(lines):
        if not line or line.startswith("#"):
            continue
        addr, _, val = line.partition("\t")
        if not _:
            continue
        try:
            slot = int(addr, 16)
        except ValueError:
            continue
        if slot in fixes and fixes[slot] != val:
            lines[i] = addr + "\t" + fixes[slot]
            changed += 1
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write("\n".join(lines))
    return changed


if __name__ == "__main__":
    main()