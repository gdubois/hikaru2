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