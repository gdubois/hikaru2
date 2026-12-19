"""The route-probe arming contract + watchpoint-harness liveness (pass 184 addendum).

Every "0 hits" reading on the v0.8.3 build state was a watchpoint that never armed:
--frames is the TOTAL run length, so an invocation with --from >= --frames (or past
the route plan end) ended the frame loop before the arm frame, and the tool printed
"0 hits" that read as quiet RAM. mgba_env.check_arm_window now fails loudly; these
tests gate both halves:
  1. the trap guard fires in all three armed probes (ramwp, glyphsrc, blitwp);
  2. the harness is alive: a sanity WP on the name-entry queue (0x0202FFB8,
     provably written on the type_late route between f1300 and f1500) reports hits
     - 0 hits on a known-hot address means the attach is broken, not quiet RAM."""
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROM = os.path.join(ROOT, "rom", "Hikaru no Go 2 (Japan).gba")
ROUTE = os.path.join(ROOT, "tools", "routes", "name_entry_type_late.txt")
RAMWP = os.path.join(ROOT, "tools", "shared", "tools", "ramwp.py")
GLYPHSRC = os.path.join(ROOT, "tools", "glyphsrc.py")
PROBES = [RAMWP, GLYPHSRC, os.path.join(ROOT, "tools", "blitwp.py")]


def _run(tool, *args):
    return subprocess.run([sys.executable, "-X", "utf8", tool] + list(args),
                          capture_output=True, text=True)


def _hits(out):
    ran = [l for l in out.splitlines() if l.startswith("ran ")]
    assert ran, out
    return int(ran[-1].split(",")[1].split()[0])


def test_arm_window_trap_fails_loudly_in_every_probe():
    # --frames is the TOTAL run length: "--from 500 --frames 100" never reaches
    # the arm frame. The guard must exit non-zero with the "never arm" message
    # before any ROM is read, so a dummy rom path is fine.
    for tool in PROBES:
        r = _run(tool, "nonexistent.gba", "--route", ROUTE,
                 "--from", "500", "--frames", "100")
        assert r.returncode != 0, tool
        assert "never arm" in r.stdout + r.stderr, tool
        # ...and past the route plan end (type_late ends at f1388) with a
        # generous --frames: same silent-0-hits shape, same loud failure.
        r = _run(tool, "nonexistent.gba", "--route", ROUTE,
                 "--from", "2000", "--frames", "3000")
        assert r.returncode != 0, tool
        assert "never arm" in r.stdout + r.stderr, tool


def test_glyphsrc_advertises_the_r3dump_option():
    # pass 192: the composite-writer source window is the read pointer r3 at
    # store time in principle, but r3 is a scratch register by the store PC;
    # --r3dump exists so a run can capture what r3 actually holds per hit.
    r = _run(GLYPHSRC, "--help")
    assert r.returncode == 0, r.stderr
    assert "--r3dump" in r.stdout, r.stdout


def test_glyphsrc_advertises_the_pc_show_option():
    # pass 194: the top-12 pc table hides rare pcs under hot-loop noise (a
    # 21-hit stager entry vances under 240k-hit IWRAM writes); --pc-show
    # prints the exact count for one pc so a sweep can ask "did this pc fire".
    r = _run(GLYPHSRC, "--help")
    assert r.returncode == 0, r.stderr
    assert "--pc-show" in r.stdout, r.stdout


@pytest.mark.skipif(not os.path.exists(ROM), reason="base ROM not in this checkout")
def test_glyphsrc_pc_show_reports_the_exact_count():
    # Two runs on the live queue window: first harvests a firing pc from a HIT
    # line, second asks --pc-show for it and must report count >= 1.
    first = _run(GLYPHSRC, ROM, "--route", ROUTE, "--from", "1200", "--frames", "1500",
                 "--addr", "0x0202FFB8", "--max", "5")
    assert first.returncode == 0, first.stderr
    pcs = [l.split("pc=")[1].split()[0] for l in first.stdout.splitlines()
           if l.startswith("HIT ")]
    assert pcs, first.stdout
    r = _run(GLYPHSRC, ROM, "--route", ROUTE, "--from", "1200", "--frames", "1500",
             "--addr", "0x0202FFB8", "--max", "0", "--pc-show", "0x" + pcs[0])
    assert r.returncode == 0, r.stderr
    lines = [l for l in r.stdout.splitlines() if l.startswith("  pc 0x" + pcs[0] + " x")]
    assert lines, r.stdout
    n = int(lines[0].rsplit("x", 1)[1])
    assert n >= 1, r.stdout


@pytest.mark.skipif(not os.path.exists(ROM), reason="base ROM not in this checkout")
def test_glyphsrc_r3dump_prints_the_r3_window_at_each_hit():
    # Same live band window as the sanity test, two hits, --r3dump 8: every
    # hit block must carry an "r3=" label line plus its hexdump row.
    r = _run(GLYPHSRC, ROM, "--route", ROUTE, "--from", "1200", "--frames", "1500",
             "--addr", "0x0202FFB8", "--max", "2", "--r3dump", "8")
    assert r.returncode == 0, r.stderr
    out = r.stdout
    assert "r3=" in out, out
    assert any(l.startswith("      r3=") for l in out.splitlines()), out


@pytest.mark.skipif(not os.path.exists(ROM), reason="base ROM not in this checkout")
def test_sanity_watchpoint_on_the_live_queue_reports_hits():
    # 0x0202FFB8 is the name-entry queue: the type_late route writes it between
    # f1300 and f1500 (proven frame map). Arm at f1200, run to f1500 (the plan
    # ends at f1388). A live harness reports hits; the p184 "0 hits" runs were
    # all never-armed (--from 1200 --frames 300 read as "the harness is dead").
    for tool in (RAMWP, GLYPHSRC):
        r = _run(tool, ROM, "--route", ROUTE, "--from", "1200", "--frames", "1500",
                 "--addr", "0x0202FFB8", "--max", "5")
        assert r.returncode == 0, r.stderr
        assert "armed" in r.stdout, r.stdout
        assert _hits(r.stdout) > 0, \
            "%s: 0 hits on a provably-live address - the attach is dead" % tool


def test_glyphsrc_advertises_the_pc_only_option():
    # pass 195 gate 2: --pc-only emits the detail dump for hits at one pc only
    # (the pc/addr counters still total every hit), so a stager-entry sweep
    # spends its --max budget on the target pc instead of hot-loop noise.
    r = _run(GLYPHSRC, "--help")
    assert r.returncode == 0, r.stderr
    assert "--pc-only" in r.stdout, r.stdout


@pytest.mark.skipif(not os.path.exists(ROM), reason="base ROM not in this checkout")
def test_glyphsrc_pc_only_filters_the_detail_dump_to_one_pc():
    # Two runs on the live queue window (pass 195 gate 2): first harvests a
    # firing pc from a HIT line, second asks --pc-only for it. Only that pc's
    # detail blocks may print - the filter sits right after the counters, so
    # non-matching hits are still counted but spend no --max and dump nothing.
    first = _run(GLYPHSRC, ROM, "--route", ROUTE, "--from", "1200", "--frames", "1500",
                 "--addr", "0x0202FFB8", "--max", "5")
    assert first.returncode == 0, first.stderr
    pcs = [l.split("pc=")[1].split()[0] for l in first.stdout.splitlines()
           if l.startswith("HIT ")]
    assert pcs, first.stdout
    pc_arg = "0x" + pcs[0]
    r = _run(GLYPHSRC, ROM, "--route", ROUTE, "--from", "1200", "--frames", "1500",
             "--addr", "0x0202FFB8", "--max", "20", "--pc-only", pc_arg)
    assert r.returncode == 0, r.stderr
    detail = [l.split("pc=")[1].split()[0] for l in r.stdout.splitlines()
              if l.startswith("HIT ")]
    assert detail, r.stdout  # the harvested pc must fire again
    assert all(p == pcs[0] for p in detail), r.stdout  # filtered to the one pc
    assert ("--pc-only %s" % pc_arg) in r.stdout, r.stdout  # summary line


def test_sim_chain_census_pins_the_refire_rule(tmp_path):
    # pass 195 gate 1: the JP band census is 36 composite stores = 24 initial-
    # pass + 12 re-staging. A re-fire reads old = the initial pass's new value
    # (additive chain), NOT gated on old being non-zero and NOT always an
    # identical rewrite. census() accepts a rule-obeying re-staging and rejects
    # a re-fire whose old diverges from the initial pass's new.
    sim = os.path.join(ROOT, "tools", "sim_chain.py")
    good = tmp_path / "good.log"
    # 0x020329DC = BAND+4 (initial only); 0x020329FC = BAND+36 (re-staged,
    # re-fire old == initial new == 0x22222222, an identical rewrite).
    good.write_text(
        "HIT 1 f=1167 pc=08042C0A lr=08041CF3 addr=020329DC old=00000000 new=11111111 access=1\n"
        "HIT 2 f=1167 pc=08042C0A lr=08041CF3 addr=020329FC old=00000000 new=22222222 access=1\n"
        "HIT 3 f=1167 pc=08042C0A lr=08041CF3 addr=020329FC old=22222222 new=22222222 access=1\n",
        encoding="utf-8")
    r = _run(sim, str(good), "--census")
    assert r.returncode == 0, r.stderr
    assert "3 composite stores = 2 initial-pass + 1 re-staging" in r.stdout
    assert "re-fire rule (re-fire old == initial new): 1/1 words" in r.stdout

    bad = tmp_path / "bad.log"
    # same re-staged word, but the re-fire's old (0xDEADBEEF) diverges from the
    # initial pass's new (0x22222222): the additive-chain rule is violated.
    bad.write_text(
        "HIT 1 f=1167 pc=08042C0A lr=08041CF3 addr=020329FC old=00000000 new=22222222 access=1\n"
        "HIT 2 f=1167 pc=08042C0A lr=08041CF3 addr=020329FC old=DEADBEEF new=22222222 access=1\n",
        encoding="utf-8")
    r = _run(sim, str(bad), "--census")
    assert r.returncode == 0, r.stderr
    assert "re-fire rule (re-fire old == initial new): 0/1 words" in r.stdout