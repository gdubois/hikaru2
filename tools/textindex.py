#!/usr/bin/env python3
"""One catalogue for every piece of text in the patch: engine strings, painted tile art,
open leads and deliberate non-targets. Data lives in docs/text-index.tsv (tab-separated,
first line after '#' is the header). This tool expands each row's ROM ranges against the
shipped patch stages and asserts the catalogue agrees with them, so a stale row fails the
check instead of rotting. Probes record findings with --found (the write is refused if it
breaks the contract). Usage: tools/textindex.py [--check | --md | --dump ID | --todo |
--found ID [--<column> VALUE ...]]  - any TSV column works (--status, --ranges, --kind,
--palette, --notes, ...)

Gate tool: repo-shaped (one docs/text-index.tsv, one patch tree), stays by design."""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TSV = os.path.join(ROOT, "docs", "text-index.tsv")
MD = os.path.join(ROOT, "docs", "text-index.md")
STATUSES = {"painted", "shipped", "open", "dead", "kept-jp", "out-of-scope", "nothing"}
RANGE = re.compile(r"^(0x[0-9A-Fa-f]+)\+(0x[0-9A-Fa-f]+)$")

# untracked local inputs since the 2026-11-25 history purge (docs/re/upstream.md): the catalogue
# may cite them, but a bare clone has no copy to check for.
UNTRACKED = ("patches/hikago_v0.3_text.bps", "patches/upstream/", "docs/re/hikago/",
             "docs/re/graphics/", "docs/re/refs/", "tools/plate_base.png", "tools/fonts/")


def load(path=None):
    """Header + rows as dicts; blank and non-header '#' lines are skipped."""
    path = path or TSV
    lines = [ln.rstrip("\n") for ln in open(path, encoding="utf-8") if ln.strip()]
    head = lines[0].lstrip("#").lstrip().split("\t")
    body = [ln for ln in lines[1:] if not ln.startswith("#")]
    rows = []
    for ln in body:
        cols = ln.split("\t")
        row = dict(zip(head, cols))
        if len(cols) != len(head):
            row["_cols"] = (len(cols), len(head))
        rows.append(row)
    return head, rows


def stage_bytes(name):
    """{offset: (old, new)} byte strings for a gfx stage TSV."""
    out = {}
    for row in open(os.path.join(ROOT, name), encoding="utf-8"):
        if not row.strip() or row.startswith("#"):
            continue
        parts = row.rstrip("\n").split("\t")
        if len(parts) < 3:
            continue
        out[int(parts[0])] = (bytes.fromhex(parts[1]), bytes.fromhex(parts[2]))
    return out


def chains(new_stage, old_stage, a, b, c, d):
    """True when the new stage rewrites bytes the old stage wrote, chaining
    old == previous new on every byte of the intersection (a layered stage
    diffed against the earlier stage's output, e.g. code_drawerfix vs
    code_pillunshear)."""
    lo, hi = max(a, c), min(b, d)
    new = stage_bytes(new_stage)
    old = stage_bytes(old_stage)
    for o, (_old_old, old_new) in old.items():
        for i, byte in enumerate(old_new):
            off = o + i
            if not lo <= off < hi:
                continue
            hit = next(((x, v) for x, v in new.items()
                        if x <= off < x + len(v[0])), None)
            if not hit or hit[1][0][off - hit[0]] != byte:
                return False
    return True


def stage_runs(name):
    """(start, end) of every byte range the gfx stage writes, in ROM order."""
    runs = []
    for row in open(os.path.join(ROOT, name), encoding="utf-8"):
        if not row.strip() or row.startswith("#"):
            continue
        off, old = row.rstrip("\n").split("\t")[:2]
        runs.append((int(off), int(off) + len(bytes.fromhex(old))))
    return sorted(runs)


def hex_range(a, b):
    return "0x%X+0x%X" % (a, b - a)


def row_ranges(row):
    """Expanded (start, end) list for a row; '*' means the whole stage write-set."""
    if row["ranges"] == "*":
        return stage_runs(row["stage"])
    out = []
    for part in (p.strip() for p in row["ranges"].split(",")):
        if not part:
            continue
        m = RANGE.match(part)
        if not m:
            raise SystemExit("%s: bad range %r (want 0xSTART+0xLEN)" % (row["id"], part))
        a = int(m.group(1), 16)
        out.append((a, a + int(m.group(2), 16)))
    return out


def check(path=None):
    """List every way the catalogue disagrees with the shipped stages."""
    head, rows = load(path)
    bad = ["%s: row has %d columns, expected %d" % ((row["id"],) + row["_cols"])
           for row in rows if "_cols" in row]
    ids = [r["id"] for r in rows]
    if len(set(ids)) != len(ids):
        bad.append("duplicate id in text-index.tsv")
    stages = sorted(n for n in os.listdir(os.path.join(ROOT, "patches")) if n.endswith(".tsv"))
    stage_writes = {s: stage_runs(os.path.join("patches", s)) for s in stages}
    claimed = {}                       # (start, end) -> (row id, stage) owning those bytes
    for row in rows:
        if row["status"] not in STATUSES:
            bad.append("%s: unknown status %r" % (row["id"], row["status"]))
        stage = row["stage"]
        ref = stage.split(":", 1)[-1]
        if stage and not ref.startswith(UNTRACKED) \
                and not os.path.exists(os.path.join(ROOT, ref)):
            bad.append("%s: stage/referenced path missing: %s" % (row["id"], stage))
            continue
        if not (stage.startswith("patches/") and stage.endswith(".tsv")):
            if row["ranges"] == "*":
                bad.append("%s: '*' needs a patches/*.tsv stage" % row["id"])
            continue
        for a, b in row_ranges(row):
            for (c, d), (who, who_stage) in list(claimed.items()):
                if a < d and c < b and not chains(stage, who_stage, a, b, c, d):
                    bad.append("%s range %s overlaps %s" % (row["id"], hex_range(a, b), who))
            claimed[(a, b)] = (row["id"], stage)
    for stage, runs in stage_writes.items():
        for a, b in runs:
            if not [who for (c, d), (who, _stage) in claimed.items() if c <= a and b <= d]:
                bad.append("%s writes %s, no text-index row covers it" % (stage, hex_range(a, b)))
    for row in rows:
        if row["status"] not in ("open", "dead", "kept-jp", "out-of-scope", "nothing"):
            continue
        for a, b in row_ranges(row):
            for stage, runs in stage_writes.items():
                for c, d in runs:
                    if a < d and c < b:
                        bad.append("%s is %s but %s writes inside it (%s)"
                                   % (row["id"], row["status"], stage, hex_range(c, d)))
    return bad


def save(head, rows, path=None):
    """Rewrite the whole TSV, so a row can never end up with the wrong column count."""
    path = path or TSV
    out = ["# " + "\t".join(head)]
    for row in rows:
        vals = [row.get(k, "") for k in head]
        assert not any("\t" in v or "\n" in v for v in vals), vals
        out.append("\t".join(vals))
    open(path, "w", encoding="utf-8").write("\n".join(out) + "\n")


def found(rid, fields, path=None):
    """Record what a probe found on row ID (new row if it does not exist yet). The write
    is rolled back if it would leave the catalogue disagreeing with the stages."""
    path = path or TSV
    head, rows = load(path)
    before = open(path, encoding="utf-8").read()
    for row in rows:
        if row["id"] == rid:
            break
    else:
        row = {k: "" for k in head}
        row["id"] = rid
        rows.append(row)
    unknown = [k for k in fields if k not in head or k == "id"]
    if unknown:
        raise SystemExit("no such column(s): %s" % ", ".join(unknown))
    row.update(fields)
    save(head, rows, path)
    bad = check(path)
    if bad:
        open(path, "w", encoding="utf-8").write(before)
        for b in bad:
            print("text-index: " + b, file=sys.stderr)
        raise SystemExit("%s not recorded: the catalogue would disagree with the stages" % rid)
    print("%s recorded" % rid)


def todo():
    """The open targets, with where to look."""
    head, rows = load()
    for row in rows:
        if row["status"] == "open":
            print("%-22s %-18s %s" % (row["id"], row["ranges"] or "-", row["notes"]))


def md():
    """Markdown view of the catalogue, grouped by status."""
    head, rows = load()
    cols = [c for c in head if c != "notes"]
    out = ["# Text index", "",
           "Every piece of text in the patch in one place. Source of truth: "
           "`docs/text-index.tsv`, cross-checked against the shipped patch stages by "
           "`tools/textindex.py` (run from `tools/check.py`'s pytest suite).",
           "`RANGES` are ROM offsets in the post-text image; `*` means the whole write-set of "
           "`STAGE`. Notes are in the TSV only (`tools/textindex.py --dump ID`).", ""]
    for status in ("painted", "shipped", "open", "dead", "kept-jp", "out-of-scope", "nothing"):
        sel = [r for r in rows if r["status"] == status]
        if not sel:
            continue
        out += ["## %s (%d)" % (status, len(sel)), "",
                " | ".join(c.upper() for c in cols),
                " | ".join("---" for c in cols)]
        out += [" | ".join((r.get(c) or "-").replace("|", "\\|") for c in cols) for r in sel]
        out += [""]
    return "\n".join(out) + "\n"


def dump(rid):
    head, rows = load()
    for row in rows:
        if row["id"] == rid:
            for k in head:
                print("%-9s %s" % (k, row[k]))
            for a, b in row_ranges(row):
                print("%-9s %s" % ("", hex_range(a, b)))
            return
    raise SystemExit("no such id " + rid)



def fields_from(argv):
    """--column VALUE pairs after the id."""
    out = {}
    for i in range(0, len(argv), 2):
        if not argv[i].startswith("--") or i + 1 == len(argv):
            raise SystemExit("want --column VALUE pairs after the id")
        out[argv[i][2:]] = argv[i + 1]
    return out


def main():
    arg = sys.argv[1] if len(sys.argv) > 1 else "--check"
    if arg == "--md":
        open(MD, "w", encoding="utf-8").write(md())
        print(MD)
    elif arg == "--dump":
        dump(sys.argv[2])
    elif arg == "--todo":
        todo()
    elif arg == "--found":
        found(sys.argv[2], fields_from(sys.argv[3:]))
    elif arg == "--check":
        bad = check()
        for b in bad:
            print("text-index: " + b, file=sys.stderr)
        _, rows = load()
        print("%d rows, %d statuses" % (len(rows), len({r["status"] for r in rows})))
        sys.exit(1 if bad else 0)
    else:
        raise SystemExit("usage: textindex.py [--check | --md | --dump ID | --todo | "
                         "--found ID --column VALUE ...]")


if __name__ == "__main__":
    main()
