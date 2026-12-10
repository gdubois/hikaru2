"""tools/jp_backlog.py - the inventory of corpus slots still showing Japanese.
The detector was broken twice over and always printed 0: a `c[0] not in
("ptr", "rec")` filter dropped every one of the 5,944 `inline` slots, and a
`c[4].encode().decode("unicode_escape")` round-trip mangled raw-Unicode
Japanese into sub-U+3000 mojibake, so the `>= 0x3000` test rejected every real
slot. These pin the corrected scan: every kind counts, the JP test reads the
raw column directly, and pad rows (empty entry) stay out."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))

import jp_backlog  # noqa: E402

# (kind, entry, offset, hex, jp) - one row per detector branch.
ROWS = [
    ("ptr", "0x6D0470", "0x6CFF30", "82E6", "よーしっ、ニギるぞ。"),  # JP ptr -> in
    ("ptr", "0x6D0474", "0x6CFF45", "4865", "Hello world."),          # ASCII -> out
    ("inline", "0x702F78", "0x70241E", "836A", "筒井さん！"),          # inline JP -> in (kind-filter bug)
    ("rec", "0x02E014", "0x02E014", "935B", "黒番"),                   # rec JP -> in
    ("pad", "", "0x6D0404", "0000", ""),                               # empty entry -> out
]


def test_jp_slots_scan_every_kind_and_skip_ascii(tmp_path):
    path = tmp_path / "6D0470.tsv"
    with open(path, "w", encoding="utf-8") as f:
        f.write("kind\tentry\toffset\thex\tjp\n")
        for row in ROWS:
            f.write("\t".join(row) + "\n")
    out = jp_backlog.jp_slots(str(tmp_path))
    assert set(out) == {0x6D0470, 0x702F78, 0x02E014}
    assert out[0x6D0470] == ("6D0470", "よーしっ、ニギるぞ。")
    # The inline slot the old kind filter dropped, read as raw Unicode: the
    # unicode_escape round-trip used to mangle it below U+3000 so it vanished.
    assert out[0x702F78] == ("6D0470", "筒井さん！")
    assert out[0x02E014] == ("6D0470", "黒番")


def test_classify_blank_convention_and_unprocessed():
    # A JP slot whose EN row is present-but-empty follows the blank convention
    # (textins repoints it to a 1-byte NUL) and auto-classifies as `blank`, not
    # `copy` - the fix that stopped blanks masquerading as untranslated JP. A
    # slot with no EN row at all is unprocessed -> `copy`. A slot with a
    # non-empty EN row is translated and drops out of the backlog entirely.
    rows = {
        0x0245CC: ("0245CC", "コナミ"),    # JP, EN row present-but-empty -> blank
        0x687428: ("687404", "くん"),      # JP, EN row present-but-empty -> blank
        0x031BE8: ("031768", "　"),        # JP, no EN row -> copy
        0x6D0470: ("6D0470", "よーしっ"),  # JP, non-empty EN -> translated, excluded
    }
    en_values = {
        0x0245CC: "",                # present-but-empty (the blank convention)
        0x687428: "",
        0x6D0470: "Yoshitaka Waya",  # translated
    }
    verdicts = jp_backlog.classify(rows, en_values, {})
    assert verdicts == {
        0x0245CC: "blank",  # the core fix: auto-blank, not "copy"
        0x687428: "blank",
        0x031BE8: "copy",   # no EN row -> still needs a human verdict
    }
    assert 0x6D0470 not in verdicts  # translated -> out of the backlog


def test_classify_preserves_existing_verdicts():
    # Verdicts already on file always win, so re-running is idempotent and a
    # human leave/noop/ruling note survives a refresh untouched.
    rows = {0x0245CC: ("0245CC", "コナミ"), 0x031BE8: ("031768", "　")}
    en_values = {0x0245CC: ""}
    old = {
        0x0245CC: "blank:ruling 29, KONAMI removed",
        0x031BE8: "leave:full-width space",
    }
    verdicts = jp_backlog.classify(rows, en_values, old)
    assert verdicts[0x0245CC] == "blank:ruling 29, KONAMI removed"
    assert verdicts[0x031BE8] == "leave:full-width space"