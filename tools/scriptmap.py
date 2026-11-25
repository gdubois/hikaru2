"""Full-script JP->EN mapping for review (text/script.tsv).

  python3 tools/scriptmap.py [BUILT [JP_ROM [OUT.tsv]]]

Walks every `<text pointer="OFF">` in docs/re/hikago/hikago.xml (3836
pointer locations). At each location, the built ROM holds a 4-byte GBA
pointer to the current EN string; the JP ROM's value at the same location
points at the original JP string. Emits text2.py-insert-compatible rows:
  en_offset<TAB>max_len<TAB>jp<TAB>en<TAB>ptrs
so reviewing/correcting the `en` column and running build.py applies the
fix (text2.py insert repoints to free space if the edit no longer fits).
Rows keyed by en_offset; duplicate pointers merge their ptrs.
Re-run after changing text/untranslated.tsv so offsets stay current.
Control bytes (81AB newline, 844x buttons, 87xx colors) round-trip as SJIS
glyphs: keep the odd characters, they are the game's tokens.
"""
import re
import struct
import sys

XML = "docs/re/hikago/hikago.xml"


def strings(rom, off):
    end = off
    while end < len(rom) and rom[end] != 0:
        end += 1
    try:
        s = rom[off:end].decode("shift_jis")
    except UnicodeDecodeError:
        return None, None
    nxt = end + 1
    while nxt < len(rom) and rom[nxt] == 0:
        nxt += 1
    return s, nxt - off  # max_len: room until next non-NUL byte


def main(built="build/Hikaru no Go (English).gba",
         jp_rom="rom/Hikaru no Go (Japan).gba",
         out="text/script.tsv"):
    b = open(built, "rb").read()
    j = open(jp_rom, "rb").read()
    locs = re.findall(r'text pointer="([0-9a-fA-F]+)"', open(XML, encoding="utf-8").read())
    rows = {}
    skipped = 0
    for loc in locs:
        lo = int(loc, 16)
        bo = struct.unpack_from("<I", b, lo)[0] - 0x08000000
        if not (0 <= bo < len(b) - 2):
            skipped += 1
            continue
        en, maxlen = strings(b, bo)
        if en is None or len(en) < 1:
            skipped += 1
            continue
        jo = struct.unpack_from("<I", j, lo)[0] - 0x08000000
        jp = None
        if 0 <= jo < len(j) - 2:
            jp, _ = strings(j, jo)
        r = rows.get(bo)
        if r:
            r[4].append(hex(lo))
        else:
            rows[bo] = [bo, maxlen, jp or "", en, [hex(lo)]]
    with open(out, "w", encoding="utf-8", newline="") as f:
        for bo in sorted(rows):
            o, m, jp, en, ptrs = rows[bo]
            f.write("\t".join([hex(o), str(m), jp, en, " ".join(ptrs)]) + "\n")
    print(f"{len(rows)} rows -> {out} (skipped {skipped} bad pointers)")


if __name__ == "__main__":
    main(*sys.argv[1:])
