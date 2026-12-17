#!/usr/bin/env python3
"""textex.py - lossless extract/reassemble/coverage for the ROM's text.

    python3 -X utf8 tools/textex.py extract [--rom F] [--tables F] [--text text/]
    python3 -X utf8 tools/textex.py reassemble [--rom F] [--text text/]
    python3 -X utf8 tools/textex.py coverage [--rom F] [--tables F] [--text text/]

Every pointer table in docs/re/text-tables.tsv (4-byte GBA slots -> NUL-terminated
SJIS strings) becomes one text/<OFFSET>.tsv. Per table the claims are the slot
span and every string span (content + NUL); claims separated by at most
CLUSTER_GAP bytes form one cluster, and every byte of a cluster's hull must be
accounted for: bytes claimed by no table become `pad` rows (unaligned /
unreferenced pool bytes, kept verbatim - nothing inside a hull is silently
dropped). A byte inside a hull that a NEIGHBOUR table claims belongs to that
table's file, so across the corpus every hull byte is reconstructed exactly once.

The record pass then folds in the strings that only RECORD-EMBEDDED pointers
reach (docs/re/text.md, Phase-4 extension): 4-aligned u32 slots hidden in
script opcode streams (operand words of `0x54/0x55/...`-tagged records),
contiguous pointer tables txtmap's run detector missed, and a u32 label array
sitting inside the pool. A slot is accepted when its target is an unclaimed
texty string inside a pad run, or the slot itself sits in a pad run and its
target is a texty string inside the record banks (RECDOM), or the slot is part
of a contiguous run (>= 4 slots) of unclaimed pad slots targeting pad strings
(the control-code stub tables). Accepted rows go to one text/<OFFSET>.tsv per
holder cluster (REC_GAP) as `rec` rows: slot u32 + string bytes, same schema as
ptr rows, so reassemble covers their hulls byte-exactly too.

The inline pass folds in the streams the record pass never looked at (it only
tested slots/targets inside the pad universe, and the campaign/tutorial streams
sit outside every table hull): a 4-aligned slot is an `inline` row when its
target is an unclaimed NUL-terminated texty string that starts at a genuine
string boundary (string_start: a NUL before it, an embedded 0x08xxxxxx pointer
word before it - the pool's pointer-then-string layout, pass 122 - or an
opcode tag word `TAG000000` before it - the script stream's embedded-pool
layout, pass 158),
and the slot is (op) the operand word of a script opcode `TAG000000` with
TAG in OP_TAGS - the story/commentary/lesson stream proven in disasm; or
(table) part of a run of >= TABLE_MIN consecutive such slots, the short-label
tables txtmap's >= 4-slot SJIS-run detector misses; or (lit) a Thumb
`ldr rN, [pc, #imm]` code-literal in the code range (the low-ROM engine labels,
loaded by PC-relative literal from code, e.g. 0x031768 -> `交換数`).

Columns: kind, entry, offset, hex, jp. kind=ptr rows carry the slot address
(entry), the string address (offset), the string bytes WITHOUT the terminating
NUL (hex, canonical) and the cp932 decode (jp, display only; [XX] escapes).
kind=rec rows are the record-pass equivalents (entry = the embedded slot's
address); kind=inline rows the inline-pass ones. kind=pad rows fill hull gaps.
All string bytes roundtrip through
cp932 (the NEC-enabled Shift-JIS; plain shift_jis lacks 0x8740/0x8741 - see
text/CONTROL.md).

reassemble derives the hulls from the ptr+rec+inline rows alone, then proves (1)
byte of every hull is written by exactly one row (no conflicts, no holes) and
(2) every reconstructed byte equals the ROM. Any mismatch or hole = exit 1.

coverage proves the corpus accounts for every byte of the pad universe (the
unreferenced bytes inside the 101 tables' hulls): each pad byte is either
claimed by a record-pass row or remains a pad row classified as zero or
binary-record data; unaccounted must be 0. See docs/re/text.md (Phase-4).
"""
from capstone import CS_ARCH_ARM, CS_MODE_THUMB, Cs
import argparse
import bisect
import collections
import os
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROM_DEFAULT = os.path.join(ROOT, "rom", "Hikaru no Go 2 (Japan).gba")
TABLES_DEFAULT = os.path.join(ROOT, "docs", "re", "text-tables.tsv")
TEXT_DEFAULT = os.path.join(ROOT, "text")
CLUSTER_GAP = 0x10000  # pool interludes measure <= 4290 B; table->pool jumps >= 0x4A9AC
REC_GAP = 0x800        # holder-cluster radius inside a script stream
INLINE_GAP = 0x40       # inline stream hulls hug the records: the streams' data
                        # interludes are binary, not text the corpus carries
RECDOM = (0x6B0000, 0x7E0000)  # record banks: where an in-pool array's targets may live
LEAD2 = set(range(0x81, 0xA0)) | set(range(0xE0, 0xFD))  # cp932 two-byte leads
LEADC = set(range(0x81, 0xA0)) | set(range(0xE0, 0xEC))  # the game's SJIS lead classes
STR_MAX = 0x200        # longest NUL-terminated string a pointer may name
OP_TAGS = {0x54, 0x63}   # script opcodes whose u32 operand is a string pointer
TABLE_MIN = 3            # consecutive label slots that make a missed table
CODE_MAX = 0x100000      # where Thumb code (and its literal pools) lives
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


def table_claims(rom, tbls):
    """(parsed, claimed-set): slot/string bytes of every table."""
    parsed = {ts: parse_table(rom, ts, te) for ts, te in tbls}
    claimed = set()
    for ts, _ in tbls:
        slots, strs = parsed[ts]
        claimed.update(range(ts, ts + len(slots) * 4))
        for t, raw in strs.items():
            claimed.update(range(t, t + len(raw) + 1))
    return parsed, claimed


def pad_runs(rom, tbls, parsed, claimed):
    """The unreferenced pad runs inside the tables' hulls, first-table-wins
    (extract's pad model, as a plain (start, end) list)."""
    padded, runs = set(), []
    for ts, te in tbls:
        slots, strs = parsed[ts]
        spans = [(ts, te)] + [(t, t + len(raw) + 1) for t, raw in strs.items()]
        for lo, hi in hulls(spans):
            run = []
            for b in range(lo, hi):
                if b in claimed or b in padded:
                    if run:
                        runs.append((run[0], b))
                        padded.update(range(run[0], b))
                        run = []
                elif run:
                    run.append(b)
                else:
                    run = [b]
            if run:
                runs.append((run[0], run[-1] + 1))
                padded.update(range(run[0], run[-1] + 1))
    return runs


def rec_pass(rom, claimed, pads):
    """Record-embedded string pointers the tables miss.

    Returns sorted [(slot, str_off)] for unclaimed 4-aligned u32 slots whose
    target is an unclaimed NUL-terminated string, accepted by:
      texty: full cp932 decode, no C0/DEL bytes, <= STR_MAX, and it carries a
             real SJIS pair (LEADC) or (pure ASCII >= 4 chars AND target in pad);
      rule 1  target inside a pad run and texty          (pool strings records name);
      rule 2  slot inside a pad run, target inside RECDOM and texty
              (u32 pointer arrays lying inside the pool, e.g. 0x6F7320);
      rule 3  part of a contiguous run (>= 4 slots, stride 4) of unclaimed pad
              slots targeting unclaimed pad strings (control-code stub tables)."""
    pads = sorted(pads)
    starts = [s for s, _ in pads]

    def inpad(x):
        i = bisect.bisect_right(starts, x) - 1
        return i >= 0 and pads[i][0] <= x < pads[i][1]

    def cstr(t):
        z = rom.find(b"\x00", t)
        return z if 0 <= z - t <= STR_MAX else None

    def texty(t, z):
        raw = rom[t:z]
        try:
            raw.decode("cp932")
        except UnicodeDecodeError:
            return False
        if any(b < 0x20 or b == 0x7F for b in raw):
            return False
        if any(raw[i] in LEADC and i + 1 < len(raw) for i in range(len(raw))):
            return True
        return raw.isascii() and len(raw) >= 4 and inpad(t)

    acc, run = {}, []
    for a in range(0, len(rom) - 3, 4):
        v = int.from_bytes(rom[a:a + 4], "little")
        if not 0x08000000 <= v < 0x09000000:
            continue
        t = v - 0x08000000
        if a in claimed or t in claimed:
            continue
        z = cstr(t)
        if z is None:
            continue
        a_in, t_in = inpad(a), inpad(t)
        if not a_in and not t_in:
            continue
        if t_in and texty(t, z):
            acc[a] = t
        elif a_in and RECDOM[0] <= t < RECDOM[1] and texty(t, z):
            acc[a] = t
        if a_in and t_in:  # rule-3 candidate (pad slot naming a pad string);
            if run and a == run[-1][0] + 4:  # the contiguity test breaks runs
                run.append((a, t))           # at any gap, no reset needed
            else:
                if len(run) >= 4:
                    acc.update(run)
                run = [(a, t)]
    if len(run) >= 4:
        acc.update(run)
    return sorted(acc.items())


def cluster_recs(recs):
    """Group accepted (slot, str_off) by holder-address proximity (REC_GAP)."""
    out, cur = [], recs[:1]          # a patched ROM accepts no rec slots: the SJIS
    for r in recs[1:]:
        if r[0] - cur[-1][0] <= REC_GAP:
            cur.append(r)
        else:
            out.append(cur)
            cur = [r]
    if cur:                          # gate rejects the Latin strings, so this is empty
        out.append(cur)
    return out

def string_start(rom, t):
    """True when offset t is a genuine string START, by any of the ROM's three
    pool layouts:
    - the byte before it is NUL (the plain NUL-terminated pool);
    - the word before it is an embedded 0x08xxxxxx pointer (the pool's
      pointer-then-string layout; the rename confirmation 0x6FDFB8 sits behind
      the word 0x086FE060 at 0x6FDFB4 - pass 122);
    - the word before it is an opcode tag word `TAG000000` (the script stream's
      embedded-pool layout: string data sits right behind an opcode word.
      正解です。 at 0x6DE960 follows the OP11 word 0x11000000, while its twin
      不正解です。 at 0x6DE96B follows a NUL and was always accepted - so the
      correct-answer feedback displayed untranslated Japanese while the
      incorrect one displayed "Incorrect." - pass 158)."""
    if t < 1:
        return False
    if rom[t - 1] == 0:
        return True
    if t < 4:
        return False
    w = int.from_bytes(rom[t - 4:t], "little")
    if 0x08000000 <= w < 0x09000000:
        return True
    return not w & 0xFFFFFF


def texty_str(rom, t):
    """End (NUL) offset if t starts a real string: <= STR_MAX, decodes fully as
    cp932, no C0/DEL bytes, and carries at least one SJIS lead pair."""
    z = rom.find(b"\x00", t)
    if not 0 <= z - t <= STR_MAX:
        return None
    raw = rom[t:z]
    try:
        raw.decode("cp932")
    except UnicodeDecodeError:
        return None
    if any(b < 0x20 or b == 0x7F for b in raw):
        return None
    return z if any(b in LEADC for b in raw) else None


def code_literals(rom):
    """[(pool_addr, target)] for every Thumb `ldr rN, [pc, #imm]` in the code
    range whose resolved literal is a 0x08xxxxxx pointer (tools/disasm.py's pool
    annotation, run over the whole code range instead of one window)."""
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    out, a, top = [], 0, min(CODE_MAX, len(rom))
    while a < top:
        ins = next(md.disasm(rom[a:a + 4], a), None)
        if ins is None:
            a += 2
            continue
        a += ins.size
        if ins.mnemonic == "ldr" and "[pc" in ins.op_str:
            pool = ((ins.address + 4) & ~3) + \
                int(ins.op_str.split("#")[-1].rstrip("]"), 0)
            v = int.from_bytes(rom[pool:pool + 4], "little")
            if 0x08000000 <= v < 0x09000000:
                out.append((pool, v - 0x08000000))
    return out


def inline_pass(rom, claimed):
    """The strings outside every table hull that the record pass never tested.
    A 4-aligned slot is accepted when its target is an unclaimed string START
    (string_start: a NUL before it, an embedded pointer word before it, or an
    opcode tag word before it) that texty_str accepts, and the slot is:
      op    the operand word of a script opcode `TAG000000`, TAG in OP_TAGS -
            the story/commentary/lesson stream (0x3B700 dispatches the opcode
            word, 0x3B74C `ldr r1,[r1,#4]` loads this operand);
      table part of a run of >= TABLE_MIN consecutive accepted slots - the short
            label tables txtmap's >= 4-slot SJIS-run detector misses;
      lit   a Thumb code-literal (code_literals) - the low-ROM engine labels.
    Returns sorted [(slot, str_off)]."""
    qual = {}
    for a in range(0, len(rom) - 3, 4):
        v = int.from_bytes(rom[a:a + 4], "little")
        if not 0x08000000 <= v < 0x09000000:
            continue
        t = v - 0x08000000
        if t == 0 or a in claimed or t in claimed or not string_start(rom, t):
            continue
        if texty_str(rom, t) is None:
            continue
        qual[a] = t
    acc = {}
    for a, t in qual.items():
        w = int.from_bytes(rom[a - 4:a], "little") if a >= 4 else 0
        if not w & 0xFFFFFF and (w >> 24) in OP_TAGS:
            acc[a] = t
    run = []
    for a in sorted(qual):
        if run and a == run[-1] + 4:
            run.append(a)
            continue
        if len(run) >= TABLE_MIN:
            acc.update((x, qual[x]) for x in run)
        run = [a]
    if len(run) >= TABLE_MIN:
        acc.update((x, qual[x]) for x in run)
    for pool, t in code_literals(rom):
        if pool in qual:
            acc[pool] = qual[pool]
    return sorted(acc.items())

def claim_spans(rom, pairs):
    """The bytes a (slot, str_off) list claims: each slot address plus each
    string (content + NUL)."""
    acc = set()
    for slot, t in pairs:
        acc.add(slot)
        acc.update(range(t, rom.find(b"\x00", t) + 1))
    return acc


def stream_file(rom, out_dir, cl, kind, allclaim, padded, ctl):
    """One holder-cluster stream file: `kind` rows for its slots, pad rows for
    every hull byte nothing claims. Returns (base, slots, hull B, pad B)."""
    base = cl[0][0]
    spans = [(a, a + 4) for a, _ in cl] + [
        (t, rom.find(b"\x00", t) + 1) for _, t in cl]
    pads, hsize = [], 0
    for lo, hi in hulls(spans, INLINE_GAP if kind == "inline" else CLUSTER_GAP):
        hsize += hi - lo
        run = []
        for b in range(lo, hi):
            if b in allclaim or b in padded:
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
    padb = sum(len(p[1]) for p in pads)
    lines = ["# %s stream 0x%06X  slots %d  hull %d B  pad %d B" %
             (kind, base, len(cl), hsize, padb), HEAD]
    for a, t in cl:
        z = rom.find(b"\x00", t)
        jp, codes = walk(rom[t:z])
        ctl.update(codes)
        lines.append("%s\t0x%06X\t0x%06X\t%s\t%s" %
                     (kind, a, t, rom[t:z].hex().upper(), jp))
    for off, raw in pads:
        lines.append("pad\t\t0x%06X\t%s\t" % (off, raw.hex().upper()))
    with open(os.path.join(out_dir, "%06X.tsv" % base), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    return (base, len(cl), hsize, padb)


def extract(rom_path, tables_path, out_dir):
    """Write text/<OFF>.tsv per table, record cluster and inline cluster."""
    rom = open(rom_path, "rb").read()
    tbls = tables(tables_path)
    os.makedirs(out_dir, exist_ok=True)
    # the TSVs are all generated output; drop stale ones before rewriting
    for name in os.listdir(out_dir):
        if name.endswith(".tsv"):
            os.remove(os.path.join(out_dir, name))
    parsed, claimed = table_claims(rom, tbls)
    recs = rec_pass(rom, claimed, pad_runs(rom, tbls, parsed, claimed))
    rec_claim = claim_spans(rom, recs)
    inls = inline_pass(rom, claimed | rec_claim)
    inl_claim = claim_spans(rom, inls)
    allclaim = claimed | rec_claim | inl_claim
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
                if b in allclaim or b in padded:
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
    rstats = [stream_file(rom, out_dir, cl, "rec", allclaim, padded, ctl)
               for cl in cluster_recs(recs)]
    istats = [stream_file(rom, out_dir, cl, "inline", allclaim, padded, ctl)
              for cl in cluster_recs(inls)]
    md = ["# Control bytes (generated by tools/textex.py extract)", "",
          "Codes seen inside the extracted strings that decode to control, symbol or",
          "number-pictograph characters (Unicode categories Cc/Cf/So/Sm/No), or that",
          "plain Shift-JIS cannot decode at all. The hex column of every TSV keeps",
          "them verbatim; the jp column shows their glyph. `0x81AB` is the engine's",
          "line break (docs/re/text.md); the others are catalogued, not semantically",
          "decoded - treat them as opaque when translating. `rec`-row stub strings",
          "(a single control byte) are the engine's control-code arguments, not",
          "translatable text.", "",
          "| code | glyph | Unicode name | shift_jis | count |",
          "|---|---|---|---|---|"]
    for code, n in ctl.most_common():
        g = code.decode("cp932", "replace")
        try:
            code.decode("shift_jis")
            sj = "yes"
        except UnicodeDecodeError:
            sj = "**no (cp932 only)**"
        md.append("| `%s` | %s | %s | %s | %d" %
                  (code.hex().upper(), g, unicodedata.name(g, "?"), sj, n))
    with open(os.path.join(out_dir, "CONTROL.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md) + "\n")
    return stats, rstats, istats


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
    """Prove the corpus against the ROM. Returns (n_files, problems, holes)."""
    rom = open(rom_path, "rb").read()
    files = read_text(text_dir)
    writes, problems = {}, []
    for ts, rows in files:
        for kind, entry, off, raw in rows:
            if kind in ("ptr", "rec", "inline"):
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
        ptr = [r for r in rows if r[0] in ("ptr", "rec", "inline")]
        entries = [r[1] for r in ptr]
        strs = {}
        for _, _, off, raw in ptr:
            strs.setdefault(off, raw)
        spans = [(e, e + 4) for e in entries] + \
                [(o, o + len(r) + 1) for o, r in strs.items()]
        gap = INLINE_GAP if any(r[0] == "inline" for r in rows) else CLUSTER_GAP
        for lo, hi in hulls(spans, gap):
            holes.extend((ts, b) for b in range(lo, hi) if b not in writes)
    return len(files), problems, holes


def coverage(rom_path, tables_path, text_dir):
    """Pad-universe accounting: every unreferenced byte inside the 101 tables'
    hulls is either claimed by a record-pass row or a pad row (zero/binary)."""
    rom = open(rom_path, "rb").read()
    tbls = tables(tables_path)
    parsed, claimed = table_claims(rom, tbls)
    pads = pad_runs(rom, tbls, parsed, claimed)
    recs = rec_pass(rom, claimed, pads)
    slots, strs, pad_rows = set(), {}, []
    for ts, rows in read_text(text_dir):
        for kind, entry, off, raw in rows:
            if kind in ("ptr", "rec", "inline"):
                if kind != "ptr":
                    slots.add(entry)
                strs.setdefault(off, raw)
            elif kind == "pad":
                pad_rows.append((off, off + len(raw)))
    claimed_pad = set()
    for a in slots:
        claimed_pad.update(b for b in range(a, a + 4) if any(s <= b < e for s, e in pads))
    for t, raw in strs.items():
        claimed_pad.update(b for b in range(t, t + len(raw) + 1)
                           if any(s <= b < e for s, e in pads))
    row_bytes = set()
    for s, e in pad_rows:
        row_bytes.update(range(s, e))
    pad_total, unaccounted, cls = 0, [], collections.Counter()
    for s, e in pads:
        for b in range(s, e):
            pad_total += 1
            if b in claimed_pad or b in row_bytes:
                continue
            unaccounted.append(b)
    # classify only pad-universe bytes carried by pad rows: rec-stream pad
    # rows can spill outside the table hulls, and rec claims can overlap runs
    for s, e in pad_rows:
        for ps, pe in pads:
            a, z = max(s, ps), min(e, pe)
            for b in range(a, z):
                if b in claimed_pad:
                    continue
                q = b & ~3
                if a <= q and q + 4 <= z and all(
                        0x08000000 <= int.from_bytes(rom[x:x + 4], "little")
                        < 0x09000000 for x in range(q, q + 4, 4)):
                    cls["u32-ptr-array"] += 1
                elif rom[b] == 0:
                    cls["zero"] += 1
                else:
                    cls["binary-record-data"] += 1
    n_str = len({t for t in strs})
    print("pad universe: %d B in %d runs (inside the 101 tables' hulls)" %
          (pad_total, len(pads)))
    print("  rec/inline claims: %d slots / %d strings -> %d pad bytes" %
          (len(slots), n_str, len(claimed_pad)))
    for k in ("zero", "u32-ptr-array", "binary-record-data"):
        print("  pad rows, %s: %d B" % (k, cls.get(k, 0)))
    print("  unaccounted: %d" % len(unaccounted))
    if unaccounted:
        print("    first: %s" % ["%06X" % b for b in unaccounted[:10]])
    balanced = len(claimed_pad) + sum(cls.values()) == pad_total
    print("  claims + pad rows == pad universe: %s" % balanced)
    return len(unaccounted) == 0 and balanced


def scan(rom_path, tables_path, text_dir):
    """Miss/drift report + review tier. Re-runs the accept pipeline in memory
    and diffs it against the inline rows on disk (exit 1 on any drift), then
    lists the review tier: unclaimed texty targets the start rule rejects even
    with the pointer-word relaxation, that op- or lit-qualification WOULD take.
    Those are candidates for a future rule widening - printed, never accepted
    (pass 122: the relaxed rule's review tier is mid-data slots whose target
    starts inside binary, correctly rejected)."""
    rom = open(rom_path, "rb").read()
    tbls = tables(tables_path)
    parsed, claimed = table_claims(rom, tbls)
    recs = rec_pass(rom, claimed, pad_runs(rom, tbls, parsed, claimed))
    inls = inline_pass(rom, claimed | claim_spans(rom, recs))
    disk = {}
    for _ts, rows in read_text(text_dir):
        for kind, entry, off, _raw in rows:
            if kind == "inline":
                disk[entry] = off
    mem = dict(inls)
    missing = [(a, t) for a, t in inls if disk.get(a) != t]
    extra = [(a, o) for a, o in sorted(disk.items()) if mem.get(a) != o]
    for a, t in missing:
        z = rom.find(b"\x00", t)
        jp, _ = walk(rom[t:z])
        print("MISSING %06X -> %06X  %s" % (a, t, jp[:60]))
    for a, o in extra:
        t = mem.get(a)
        print("STALE   %06X  disk %06X  memory %s" %
              (a, o, ("%06X" % t) if t else "-"))
    allclaim = claimed | claim_spans(rom, recs) | claim_spans(rom, inls)
    lits = {p for p, _ in code_literals(rom)}
    review = []
    for a in range(0, len(rom) - 3, 4):
        v = int.from_bytes(rom[a:a + 4], "little")
        if not 0x08000000 <= v < 0x09000000:
            continue
        t = v - 0x08000000
        if t == 0 or a in allclaim or t in allclaim:
            continue
        if texty_str(rom, t) is None or string_start(rom, t):
            continue
        w = int.from_bytes(rom[a - 4:a], "little") if a >= 4 else 0
        op = (not w & 0xFFFFFF) and (w >> 24) in OP_TAGS
        if op or a in lits:
            review.append((a, t))
    print("review tier: %d (start rule rejects, op/lit would take)" % len(review))
    for a, t in review:
        z = rom.find(b"\x00", t)
        jp, _ = walk(rom[t:z])
        print("  %06X -> %06X  %s" % (a, t, jp[:60]))
    print("scan: %d missing, %d stale" % (len(missing), len(extra)))
    return not (missing or extra)


def main():
    ap = argparse.ArgumentParser(prog="textex.py")
    ap.add_argument("cmd",
                    choices=["extract", "reassemble", "coverage", "scan"])
    ap.add_argument("--rom", default=ROM_DEFAULT)
    ap.add_argument("--tables", default=TABLES_DEFAULT)
    ap.add_argument("--text", default=TEXT_DEFAULT)
    a = ap.parse_args()
    if a.cmd == "coverage":
        raise SystemExit(0 if coverage(a.rom, a.tables, a.text) else 1)
    if a.cmd == "scan":
        raise SystemExit(0 if scan(a.rom, a.tables, a.text) else 1)
    if a.cmd == "extract":
        stats, rstats, istats = extract(a.rom, a.tables, a.text)
        print("extracted %d tables  %d slots  %d strings  hull %d B  pad %d B" %
              (len(stats), sum(s[1] for s in stats), sum(s[2] for s in stats),
               sum(s[3] for s in stats), sum(s[4] for s in stats)))
        print("record pass: %d streams  %d slots  hull %d B  pad %d B" %
              (len(rstats), sum(r[1] for r in rstats),
               sum(r[2] for r in rstats), sum(r[3] for r in rstats)))
        print("inline pass: %d streams  %d slots  hull %d B  pad %d B" %
              (len(istats), sum(i[1] for i in istats),
               sum(i[2] for i in istats), sum(i[3] for i in istats)))
    n, problems, holes = reassemble(a.rom, a.text)
    n_ok = 0
    for ts, rows in read_text(a.text):
        nbytes = sum(4 + len(r[3]) + 1
                     for r in rows if r[0] in ("ptr", "rec", "inline")) + \
                 sum(len(r[3]) for r in rows if r[0] == "pad")
        fails = [x for x in problems if x[0] == ts] + [x for x in holes if x[0] == ts]
        if fails:
            print("FAIL %06X: %d problems, e.g. %s" % (ts, len(fails), fails[:2]))
        else:
            n_ok += 1
            print("OK   %06X: %d B verified" % (ts, nbytes))
    print("%d/%d streams byte-identical; %d write problems, %d hull holes" %
          (n_ok, n, len(problems), len(holes)))
    raise SystemExit(0 if n_ok == n and not problems and not holes else 1)


if __name__ == "__main__":
    main()
