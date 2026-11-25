#!/usr/bin/env python3
"""splitstatus.py - move the append-only pass log out of docs/status.md into docs/passes/<slug>.md.

status.md had grown past 150 KB. Every session starts by reading the instructions file and the Resume
block, and the whole pass log rode along. The standing sections stay in status.md; every later `## `
section becomes one file, listed in a Pass log block.

    python3 tools/splitstatus.py          # split (refuses unless the reassembly is byte-identical)
    python3 tools/splitstatus.py --check  # the split is still complete (gated by tests/test_statussplit.py)

`--check` reads what is on disk and returns problems, empty when the list matches the files, every file
still starts with its `## ` heading, and no log section has crept back into status.md.

Gate tool: repo-shaped (this repo's docs/status.md and docs/passes/), stays by design.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATUS = os.path.join(ROOT, "docs", "status.md")
PASSES = os.path.join(ROOT, "docs", "passes")
HEADINGS = re.compile(r"(?m)^(?=## )")
HEAD_TITLES = {"Resume here", "Done", "In progress", "Next", "Open bugs", "Pass log"}


def title(section):
    return section[3:].split("\n", 1)[0].strip()


def is_head(section):
    t = title(section).split(" (")[0]
    return t in HEAD_TITLES


def slug(section):
    return re.sub(r"[^a-z0-9]+", "-", title(section).lower()).strip("-")


def split_sections(text):
    """(preamble, [section, ...]) - every byte of `text` is in exactly one piece."""
    parts = HEADINGS.split(text)
    return parts[0], parts[1:]


def pointer(names):
    return (
        "## Pass log\n"
        "One file per entry, listed below; `grep -rn \"pass 49\" docs/passes/` finds one by number. "
        "A new entry is a new file (heading slugged, lowercase) plus its line here - "
        "`python3 tools/splitstatus.py --check` fails on a file that is missing from the list or missing "
        "from disk.\n\n" + "".join("- docs/passes/%s\n" % n for n in names)
    )


def check():
    problems = []
    text = open(STATUS, newline="", encoding="utf-8").read()
    _, sections = split_sections(text)
    log = [s for s in sections if not is_head(s) and title(s) != "Pass log"]
    if log:
        problems.append("status.md still holds log sections: %s" % [title(s) for s in log])
    listed = re.findall(r"(?m)^- docs/passes/(\S+\.md)$", text)
    if not listed:
        problems.append("status.md has no Pass log list")
    on_disk = sorted(f for f in os.listdir(PASSES) if f.endswith(".md")) if os.path.isdir(PASSES) else []
    for name in sorted(set(listed) - set(on_disk)):
        problems.append("listed but missing: docs/passes/%s" % name)
    for name in sorted(set(on_disk) - set(listed)):
        problems.append("on disk, not listed: docs/passes/%s" % name)
    if len(listed) != len(set(listed)):
        problems.append("Pass log lists a file twice")
    for name in on_disk:
        body = open(os.path.join(PASSES, name), newline="", encoding="utf-8").read()
        if not body.startswith("## ") or not body.strip():
            problems.append("docs/passes/%s does not start with a heading" % name)
        elif slug(body) != name[:-3]:
            problems.append("docs/passes/%s is not the slug of its heading" % name)
    return problems


def run():
    text = open(STATUS, newline="", encoding="utf-8").read()
    pre, sections = split_sections(text)
    cut = next((i for i, s in enumerate(sections) if not is_head(s)), len(sections))
    head = [s for s in sections[:cut] if title(s) != "Pass log"]
    log = sections[cut:]
    listed = re.findall(r"(?m)^- docs/passes/(\S+\.md)$", text)
    new = []
    for s in log:
        name = slug(s) + ".md"
        if name in listed + new:
            raise SystemExit("two log sections slug the same: %s" % name)
        new.append(name)
    os.makedirs(PASSES, exist_ok=True)
    for name, s in zip(new, log):
        with open(os.path.join(PASSES, name), "w", newline="", encoding="utf-8") as fh:
            fh.write(s)
    back = "".join(open(os.path.join(PASSES, n), newline="", encoding="utf-8").read() for n in new)
    if back != "".join(log):
        raise SystemExit("reassembly is not byte-identical - status.md left untouched")
    head_text = "".join(head)
    sep = "" if head_text.endswith("\n\n") else "\n"
    with open(STATUS, "w", newline="", encoding="utf-8") as fh:
        fh.write(pre + head_text + sep + pointer(listed + new))
    print("%d log sections -> docs/passes/ (%d bytes in, %d out); reassembly byte-identical"
          % (len(new), len("".join(log)), len(back)))


if __name__ == "__main__":
    if "--check" in sys.argv:
        bad = check()
        for b in bad:
            print(b)
        sys.exit(1 if bad else 0)
    run()
