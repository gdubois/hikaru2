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
    stats, rstats, istats = textex.extract(ROM, TABLES, str(out))
    assert len(stats) == 103
    assert len(rstats) == 13
    assert len(istats) == 100
    return str(out)


def test_roundtrip_is_byte_exact_on_every_table(corpus):
    n, problems, holes = textex.reassemble(ROM, corpus)
    assert n == 216, "103 tables + 13 record streams + 100 inline streams"
    assert problems == [], problems[:5]
    assert holes == [], ["%06X@%06X" % (b, ts) for ts, b in holes[:5]]


def test_extraction_counts_match_phase_1_facts(corpus):
    stats, rstats, istats = textex.extract(ROM, TABLES, corpus + "_again")
    assert sum(s[1] for s in stats) == 1106, "pointer slots (docs/re/text.md)"
    assert sum(s[2] for s in stats) == 1094, "distinct strings"
    strs = {}
    for _, rows in textex.read_text(corpus):
        for kind, _entry, off, raw in rows:
            if kind == "ptr":
                strs.setdefault(off, raw)
    # claimed bytes are disjoint: 1106 slot spans + 1093 string spans incl. NUL
    assert 1106 * 4 + sum(len(r) + 1 for r in strs.values()) == 37644
    # pads are disjoint by construction and fill the hulls' unclaimed bytes
    pad = sum(s[4] for s in stats) + sum(r[3] for r in rstats)
    assert pad == 3875 + 13462, pad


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


def test_inline_streams_carry_the_story_and_lesson_text(corpus):
    """The text pass-14 called unextractable: the campaign story bubble, the
    tutorial lesson labels, the FX-collection engine line and the low-ROM engine
    labels (docs/re/text.md, inline pass). Each renders from a repointable slot."""
    want = {0x702F78: 0x70241E,  # blue bubble 「筒井さん！」 (opcode 0x54 operand)
            0x750B5C: 0x7509CC,  # lesson label 「1-1.囲碁とは」 (missed table)
            0x6F1E08: 0x6F1604,  # 碁石ブラウザへ (opcode 0x63 operand)
            0x031768: 0x081644,  # 交換数 (Thumb code literal)
            0x6879A0: 0x081684}  # 石取り (missed short-label table)
    rows = {}
    for _ts, rs in textex.read_text(corpus):
        for kind, entry, off, _raw in rs:
            if kind == "inline":
                rows[entry] = off
    assert len(rows) == 5957, "inline slots"
    for slot, off in want.items():
        assert rows.get(slot) == off, "no inline row %06X -> %06X" % (slot, off)


def test_dropped_inline_row_leaves_a_detectable_hole(corpus, tmp_path):
    work = tmp_path / "text"
    shutil.copytree(corpus, work)
    victim = work / "702B48.tsv"  # the campaign story stream
    lines = victim.read_text(encoding="utf-8").splitlines()
    # the 「筒井さん！」 row: a short string, so the pool hull bridges its gap
    i = next(k for k, ln in enumerate(lines) if ln.startswith("inline\t0x702F78\t"))
    victim.write_text("\n".join(lines[:i] + lines[i + 1:]) + "\n", encoding="utf-8")
    _, problems, holes = textex.reassemble(ROM, str(work))
    assert holes, "a removed inline row left its string bytes unaccounted"


def test_string_start_accepts_every_pool_layout():
    """pass-158: the inline pass used to accept only NUL-preceded starts and so
    missed the ROM's other two pool layouts - the rename confirmation sits behind
    an embedded 0x08xxxxxx pointer word (pass 122) and 正解です。 behind an opcode
    tag word 0x11000000 - and both displayed untranslated Japanese while their
    twins translated fine. Pin all three acceptances plus the rejects."""
    s = b"test\x00"
    assert textex.string_start(b"\x00" + s, 1)                # plain NUL-preceded pool
    assert textex.string_start(b"\x60\xe0\x6f\x08" + s, 4)    # embedded 0x086FE060 pointer
    assert textex.string_start(b"\x00\x00\x00\x11" + s, 4)    # opcode tag word 0x11000000
    assert not textex.string_start(b"A" + s, 1)               # ordinary text byte
    assert not textex.string_start(b"\x78\x56\x34\x12" + s, 4)  # data word, low bits set
    assert not textex.string_start(s, 0)                      # nothing before offset 0


def test_fresh_extract_claims_the_pass_158_misses(corpus):
    """The 13 slots the relaxation claimed, pinned at the corpus level: the six
    rank-record arrows, the hiragana palette row and the six display strings -
    the two headline misses (正解です。 opcode-tag layout, rename confirmation
    pointer-word layout) plus their twins."""
    claimed = {}
    for _, rows in textex.read_text(corpus):
        for kind, entry, _off, raw in rows:
            if kind == "inline" and entry is not None:
                claimed.setdefault(entry, raw)
    arrow = b"\x81\xab"
    for slot in (0x01BA70, 0x01BA98, 0x01BACC, 0x01CC34, 0x01CC5C, 0x01CC90):
        assert claimed.get(slot) == arrow, hex(slot)
    assert claimed.get(0x036FB4, b"")[:4] == bytes.fromhex("82A082A2")  # あいう
    assert claimed.get(0x6C767C) == "１Ｐとして接続されました。".encode("cp932")
    assert claimed.get(0x6D32A8) == "セーブして中断しますか？".encode("cp932")
    assert claimed.get(0x6DEBBC) == "正解です。".encode("cp932")
    assert claimed.get(0x6F0894) == "   Д：着手↓   Е：戻す↓  ЗИ：終了".encode("cp932")
    assert claimed.get(0x6FA208) == "↓上書きしてもよろしいですか".encode("cp932")
    assert claimed.get(0x6FEA1C) == "自分の名前を変更します↓よろしいですか？".encode("cp932")
