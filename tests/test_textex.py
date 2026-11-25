"""Phase-4 text corpus pinned against the shipped dump: extract -> reassemble must
rebuild every byte of all 101 pointer tables AND the 13 record-pass streams
(docs/re/text.md Phase-4 + Phase-4 extension), and the coverage report must
account for every pad-universe byte. A dropped pad/rec row or a wrong hex byte
must fail here, not in phase 7."""
import os
import shutil
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))

import textex  # noqa: E402

ROOT = os.path.join(HERE, "..")
ROM = os.path.join(ROOT, "rom", "Hikaru no Go 2 (Japan).gba")
TABLES = os.path.join(ROOT, "docs", "re", "text-tables.tsv")

if not os.path.exists(ROM):
    pytest.skip("needs the shipped ROM", allow_module_level=True)


@pytest.fixture(scope="module")
def corpus(tmp_path_factory):
    out = tmp_path_factory.mktemp("text")
    stats, rstats = textex.extract(ROM, TABLES, str(out))
    assert len(stats) == 101
    assert len(rstats) == 13
    return str(out)


def test_roundtrip_is_byte_exact_on_every_table(corpus):
    n, problems, holes = textex.reassemble(ROM, corpus)
    assert n == 114, "101 tables + 13 record streams"
    assert problems == [], problems[:5]
    assert holes == [], ["%06X@%06X" % (b, ts) for ts, b in holes[:5]]


def test_extraction_counts_match_phase_1_facts(corpus):
    stats, rstats = textex.extract(ROM, TABLES, corpus + "_again")
    assert sum(s[1] for s in stats) == 1104, "pointer slots (docs/re/text.md)"
    assert sum(s[2] for s in stats) == 1092, "distinct strings"
    strs = {}
    for _, rows in textex.read_text(corpus):
        for kind, _entry, off, raw in rows:
            if kind == "ptr":
                strs.setdefault(off, raw)
    # claimed bytes are disjoint: 1104 slot spans + 1092 string spans incl. NUL
    assert 1104 * 4 + sum(len(r) + 1 for r in strs.values()) == 37629
    # pads are disjoint by construction and fill the hulls' unclaimed bytes
    pad = sum(s[4] for s in stats) + sum(r[3] for r in rstats)
    assert pad == 3875 + 13490, pad


def test_coverage_accounted_for_every_pad_byte(corpus):
    """The 8,898 B pad universe of the 101 tables must decompose completely:
    record-pass claims + zero pad + binary-record pad, 0 unaccounted."""
    assert textex.coverage(ROM, TABLES, corpus)

def test_dropped_pad_row_leaves_a_detectable_hole(corpus, tmp_path):
    work = tmp_path / "text"
    shutil.copytree(corpus, work)
    victim = next(p for p in os.listdir(work)
                  if any(ln.startswith("pad\t") for ln in
                         open(work / p, encoding="utf-8").read().splitlines()))
    lines = open(work / victim, encoding="utf-8").read().splitlines()
    (work / victim).write_text(
        "\n".join(ln for ln in lines if not ln.startswith("pad\t")) + "\n",
        encoding="utf-8")
    _, problems, holes = textex.reassemble(ROM, str(work))
    assert holes, "a removed pad row left an unaccounted hull byte undetected"


def test_dropped_rec_row_leaves_a_detectable_hole(corpus, tmp_path):
    work = tmp_path / "text"
    shutil.copytree(corpus, work)
    victim = work / "6F7320.tsv"  # the in-pool u32 label array
    lines = victim.read_text(encoding="utf-8").splitlines()
    i = next(k for k, ln in enumerate(lines) if ln.startswith("rec\t"))
    victim.write_text("\n".join(lines[:i] + lines[i + 1:]) + "\n", encoding="utf-8")
    _, problems, holes = textex.reassemble(ROM, str(work))
    assert holes, "a removed rec row left its string bytes unaccounted"


def test_corrupted_hex_byte_is_caught(corpus, tmp_path):
    work = tmp_path / "text"
    shutil.copytree(corpus, work)
    victim = work / "6B1440.tsv"
    lines = victim.read_text(encoding="utf-8").splitlines()
    i = next(k for k, ln in enumerate(lines) if ln.startswith("ptr\t"))
    kind, entry, off, hx, jp = lines[i].split("\t")
    lines[i] = "\t".join((kind, entry, off, "%02X" % (int(hx[:2], 16) ^ 0xFF) + hx[2:], jp))
    victim.write_text("\n".join(lines) + "\n", encoding="utf-8")
    _, problems, _ = textex.reassemble(ROM, str(work))
    assert any("mismatch" in p[1] for p in problems), problems[:3]
