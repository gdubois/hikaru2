"""Bulk compliance gate for the copy rules (tools/shared/TRANSLATION-RULES.md
2 and 3; decisions.md 20): Western name order and glossary Avoid spellings,
checked against the whole shipped overlay (text/EN/slots.tsv - game 2 has no
upstream text stage, the overlay is the corpus). Ported from game 1's
tools/compliance.py; keep the pairs in sync with glossary.md.

  python3 tools/compliance.py            exit 1 on any violation
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import slots  # noqa: E402

# (family, given) JP-order pairs from glossary.md Characters
ORDER_PAIRS = [("Shindou", "Hikaru"), ("Shindou", "Heihachi"),
               ("Fujisaki", "Akari"), ("Touya", "Akira"), ("Touya", "Kogyo"),
               ("Tsutsui", "Kimihiro"), ("Mitani", "Yuuki"),
               ("Waya", "Yoshitaka"), ("Sumikoro", "Shinichiro"),
               ("Fukui", "Yuta"), ("Nase", "Asami"), ("Ochi", "Kosuke"),
               ("Kadowaki", "Tatsuhiko"), ("Tsubaki", "Toshiro"),
               ("Honda", "Toshinori"), ("Saeki", "Koji"), ("Iijima", "Ryo"),
               ("Makishiba", "Mitsuru"), ("Ashihara", "Hiroyuki")]
AVOID = ["Toya", "Shindo", "Shindoh", "Tsitsui", "Sa-i", "Fujiwara",
         "Toshirou", "Saeki Kouji", "Gocharo", "Kojuro"]


def violations(lines=None):
    """lines: iterable of (label, text); default = every overlay row."""
    if lines is None:
        lines = [(f"0x{slot:X}", text)
                 for slot, text in slots.read_slots(
                     os.path.join(ROOT, "text", "EN", "slots.tsv"))]
    probs = []
    for label, text in lines:
        for fam, giv in ORDER_PAIRS:
            if re.search(rf"\b{fam} {giv}\b", text):
                probs.append(f"{label}: JP name order: {fam} {giv} in {text[:60]!r}")
        for w in AVOID:
            pat = rf"\b{w}\b(?! no Sai)" if w == "Fujiwara" else rf"\b{w}\b"
            if re.search(pat, text):
                probs.append(f"{label}: Avoid spelling {w} in {text[:60]!r}")
    return probs


if __name__ == "__main__":
    probs = violations()
    for p in probs:
        print(p)
    print(f"compliance: {len(probs)} violation(s)")
    sys.exit(1 if probs else 0)
