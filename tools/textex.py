#!/usr/bin/env python3
"""textex.py - lossless extract/reassemble for the 101 conversation pointer tables.

    python3 -X utf8 tools/textex.py extract [--rom F] [--tables F] [--text text/]
    python3 -X utf8 tools/textex.py reassemble [--rom F] [--text text/]

Every pointer table in docs/re/text-tables.tsv (4-byte GBA slots -> NUL-terminated
SJIS strings) becomes one text/<OFFSET>.tsv. Per table the claims are the slot
span and every string span (content + NUL); claims separated by at most
CLUSTER_GAP bytes form one cluster, and every byte of a cluster's hull must be
accounted for: bytes claimed by no table become `pad` rows (unaligned /
unreferenced pool bytes, kept verbatim - nothing inside a hull is silently
dropped). A byte inside a hull that a NEIGHBOUR table claims belongs to that
table's file, so across the corpus every hull byte is reconstructed exactly once.

Columns: kind, entry, offset, hex, jp. kind=ptr rows carry the slot address
(entry), the string address (offset), the string bytes WITHOUT the terminating
NUL (hex, canonical) and the cp932 decode (jp, display only; [XX] escapes).
kind=pad rows fill hull gaps. All string bytes roundtrip through cp932 (the
NEC-enabled Shift-JIS; plain shift_jis lacks 0x8740/0x8741 - see text/CONTROL.md).

reassemble derives the hulls from the ptr rows alone, then proves (1) every byte
of every hull is written by exactly one row (no conflicts, no holes) and (2)
every reconstructed byte equals the ROM. Any mismatch or hole = exit 1.
See docs/re/text.md (Phase-4 extraction).
"""
import argparse
import collections
import os
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROM_DEFAULT = os.path.join(ROOT, "rom", "Hikaru no Go 2 (Japan).gba")
TABLES_DEFAULT = os.path.join(ROOT, "docs", "re", "text-tables.tsv")
TEXT_DEFAULT = os.path.join(ROOT, "text")
CLUSTER_GAP = 0x10000  # pool interludes measure <= 4290 B; table->pool jumps >= 0x4A9AC
LEAD2 = set(range(0x81, 0xA0)) | set(range(0xE0, 0xFD))  # cp932 two-byte leads
HEAD = "kind\tentry\toffset\thex\tjp"


def tables(path):
    """[(table_start, table_end)] from docs/re/text-tables.tsv."""
    out = []
    for ln in open(path, encoding="utf-8").read().splitlines()[1:]:
        if ln.strip():
            f = ln.split("\t")
            out.append((int(f[0], 16), int(f[1], 16)))
    return out


def walk(raw):
    """(text, codes) for string bytes: text is the cp932 decode with [XX]
    escapes for control chars; codes counts control/pictograph source bytes
    (Unicode categories Cc/Cf/So/Sm/No, or pairs plain shift_jis cannot decode)."""
    out, codes, i = [], collections.Counter(), 0
    while i < len(raw):
        b = raw[i]
        if b in LEAD2 and i + 1 < len(raw):
            try:
                g = raw[i:i + 2].decode("cp932")
            except UnicodeDecodeError:
                g = None
            if g and len(g) == 1:
                try:
                    raw[i:i + 2].decode("shift_jis")
                except UnicodeDecodeError:
                    codes[raw[i:i + 2]] += 1
                if unicodedata.category(g) in ("Cc", "Cf", "So", "Sm", "No"):
                    codes[raw[i:i + 2]] += 1
                out.append(g)
                i += 2
                continue
        try:
            g = raw[i:i + 1].decode("cp932")
        except UnicodeDecodeError:
            codes[raw[i:i + 1]] += 1
            out.append("[%02X]" % b)
            i += 1
            continue
        if unicodedata.category(g) in ("Cc", "Cf"):
            codes[raw[i:i + 1]] += 1
            out.append("[%02X]" % b)
        else:
            out.append(g)
        i += 1
    return "".join(out), codes


def parse_table(rom, ts, te):
    """One table -> (slots [(entry_off, str_off)], {str_off: raw_no_nul})."""
    slots, strs = [], {}
    for off in range(ts, te, 4):
        v = int.from_bytes(rom[off:off + 4], "little")
        if not 0x08000000 <= v < 0x09000000:
            raise SystemExit("slot %06X: %08X is not a 0x08xxxxxx pointer" % (off, v))
        t = v - 0x08000000
        z = rom.find(b"\x00", t)
        if z < 0:
            raise SystemExit("string at %06X is not NUL-terminated" % t)
        strs.setdefault(t, rom[t:z])
        slots.append((off, t))
    return slots, strs


def hulls(claims, gap=CLUSTER_GAP):
    """Group sorted (start, end) claims into clusters split by gaps > gap;
    yield (lo, hi) hulls."""
    claims = sorted(claims)
    lo, hi = claims[0]
    for s, e in claims[1:]:
        if s - hi > gap:
            yield lo, hi
            lo = s
        hi = max(hi, e)
    yield lo, hi


def extract(rom_path, tables_path, out_dir):
    """Write text/<OFF>.tsv per table + CONTROL.md; return per-table stats."""
    rom = open(rom_path, "rb").read()
    tbls = tables(tables_path)
    os.makedirs(out_dir, exist_ok=True)
    parsed = {ts: parse_table(rom, ts, te) for ts, te in tbls}
    # global claim map: byte -> True for every slot/string byte of every table
    claimed = set()
    for ts, _ in tbls:
        slots, strs = parsed[ts]
        claimed.update(range(ts, ts + len(slots) * 4))
        for t, raw in strs.items():
            claimed.update(range(t, t + len(raw) + 1))
    padded = set()  # first hull (table order) to cover an unclaimed byte lists it
    stats, ctl = [], collections.Counter()
    for ts, te in tbls:
        slots, strs = parsed[ts]
        spans = [(ts, te)] + [(t, t + len(raw) + 1) for t, raw in strs.items()]
        pads, hsize = [], 0
        for lo, hi in hulls(spans):
            hsize += hi - lo
            run = []
            for b in range(lo, hi):
                if b in claimed or b in padded:
                    if run:
                        pads.append((run[0], rom[run[0]:b]))
                        padded.update(range(run[0], b))
                        run = []
                elif run:
                    run.append(b)
                else:
                    run = [b]
            if run:
                pads.append((run[0], rom[run[0]:run[-1] + 1]))
        lines = ["# table 0x%06X  slots %d  strings %d  hull %d B  pad %d B" %
                 (ts, len(slots), len(strs), hsize, sum(len(p[1]) for p in pads)), HEAD]
        for off, t in slots:  # slot order = conversation order
            raw = strs[t]
            jp, codes = walk(raw)
            ctl.update(codes)
            lines.append("ptr\t0x%06X\t0x%06X\t%s\t%s" % (off, t, raw.hex().upper(), jp))
        for off, raw in pads:
            lines.append("pad\t\t0x%06X\t%s\t" % (off, raw.hex().upper()))
        with open(os.path.join(out_dir, "%06X.tsv" % ts), "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
        stats.append((ts, len(slots), len(strs), hsize, sum(len(p[1]) for p in pads)))
    md = ["# Control bytes (generated by tools/textex.py extract)", "",
          "Codes seen inside the extracted strings that decode to control, symbol or",
          "number-pictograph characters (Unicode categories Cc/Cf/So/Sm/No), or that",
          "plain Shift-JIS cannot decode at all. The hex column of every TSV keeps",
          "them verbatim; the jp column shows their glyph. `0x81AB` is the engine's",
          "line break (docs/re/text.md); the others are catalogued, not semantically",
          "decoded - treat them as opaque when translating.", "",
          "| code | glyph | Unicode name | shift_jis | count |",
          "|---|---|---|---|---|"]
    for code, n in ctl.most_common():
        g = code.decode("cp932", "replace")
        try:
            code.decode("shift_jis")
            sj = "yes"
        except UnicodeDecodeError:
            sj = "**no (cp932 only)**"
        md.append("| `%s` | %s | %s | %s | %d |" %
                  (code.hex().upper(), g, unicodedata.name(g, "?"), sj, n))
    with open(os.path.join(out_dir, "CONTROL.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md) + "\n")
    return stats


def read_text(text_dir):
    """[(table_start, [(kind, entry|None, offset, raw)])] for text/*.tsv."""
    out = []
    for name in sorted(os.listdir(text_dir)):
        if not name.endswith(".tsv"):
            continue
        rows = []
        for ln in open(os.path.join(text_dir, name), encoding="utf-8").read().splitlines():
            if not ln.strip() or ln.startswith("#") or ln == HEAD:
                continue
            kind, entry, off, hx, _jp = ln.split("\t")
            rows.append((kind, int(entry, 16) if entry else None,
                         int(off, 16), bytes.fromhex(hx) if hx else b""))
        out.append((int(name[:-4], 16), rows))
    return out


def reassemble(rom_path, text_dir):
    """Prove the corpus against the ROM. Returns (n_tables, problems, holes)."""
    rom = open(rom_path, "rb").read()
    files = read_text(text_dir)
    writes, problems = {}, []
    for ts, rows in files:
        for kind, entry, off, raw in rows:
            if kind == "ptr":
                segs = [(entry, (0x08000000 + off).to_bytes(4, "little")),
                        (off, raw + b"\x00")]
            elif kind == "pad":
                segs = [(off, raw)]
            else:
                problems.append((ts, "unknown kind %r" % kind, ""))
                continue
            for a0, data in segs:
                for i, b in enumerate(data):
                    a = a0 + i
                    if a in writes and writes[a][0] != b:
                        problems.append((ts, "conflict at %06X (also %06X)" % (a, writes[a][1]), ""))
                    writes[a] = (b, ts)
    for a, (b, ts) in writes.items():
        if rom[a] != b:
            problems.append((ts, "ROM mismatch at %06X" % a, ""))
    holes = []
    for ts, rows in files:
        ptr = [r for r in rows if r[0] == "ptr"]
        entries = [r[1] for r in ptr]
        strs = {}
        for _, _, off, raw in ptr:
            strs.setdefault(off, raw)
        spans = [(min(entries), max(entries) + 4)] + \
                [(o, o + len(r) + 1) for o, r in strs.items()]
        for lo, hi in hulls(spans):
            holes.extend((ts, b) for b in range(lo, hi) if b not in writes)
    return len(files), problems, holes


def main():
    ap = argparse.ArgumentParser(prog="textex.py")
    ap.add_argument("cmd", choices=["extract", "reassemble"])
    ap.add_argument("--rom", default=ROM_DEFAULT)
    ap.add_argument("--tables", default=TABLES_DEFAULT)
    ap.add_argument("--text", default=TEXT_DEFAULT)
    a = ap.parse_args()
    if a.cmd == "extract":
        stats = extract(a.rom, a.tables, a.text)
        print("extracted %d tables  %d slots  %d strings  hull %d B  pad %d B" %
              (len(stats), sum(s[1] for s in stats), sum(s[2] for s in stats),
               sum(s[3] for s in stats), sum(s[4] for s in stats)))
    n, problems, holes = reassemble(a.rom, a.text)
    n_ok = 0
    for ts, rows in read_text(a.text):
        nbytes = sum(4 + len(r[3]) + 1 for r in rows if r[0] == "ptr") + \
                 sum(len(r[3]) for r in rows if r[0] == "pad")
        fails = [x for x in problems if x[0] == ts] + [x for x in holes if x[0] == ts]
        if fails:
            print("FAIL %06X: %d problems, e.g. %s" % (ts, len(fails), fails[:2]))
        else:
            n_ok += 1
            print("OK   %06X: %d B verified" % (ts, nbytes))
    print("%d/%d tables byte-identical; %d write problems, %d hull holes" %
          (n_ok, n, len(problems), len(holes)))
    raise SystemExit(0 if n_ok == n and not problems and not holes else 1)


if __name__ == "__main__":
    main()
