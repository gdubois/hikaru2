"""The boot seam (tools/mgba_boot.py): the one --poke grammar every probe shares, and
the LD_PRELOAD marker that stops the re-exec dance on its second pass."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import mgba_boot  # noqa: E402


def test_parse_pokes_reads_hex_addr_and_decimal_val():
    assert mgba_boot.parse_pokes(["800:0x0202A9A8:6"]) == [(800, 0x0202A9A8, 6, 4)]


def test_parse_pokes_accepts_the_documented_width_form():
    assert mgba_boot.parse_pokes(["800:0x03000010:2:2"]) == [(800, 0x03000010, 2, 2)]


def test_parse_pokes_masks_val_to_32_bits():
    assert mgba_boot.parse_pokes(["0:0x02000000:0x1FFFFFFFF"])[0][2] == 0xFFFFFFFF


def test_parse_pokes_rejects_wrong_field_counts():
    with pytest.raises(ValueError) as e:
        mgba_boot.parse_pokes(["800:0x0202A9A8"])
    assert "FRAME:ADDR:VAL" in str(e.value)


def test_parse_pokes_rejects_negative_fields():
    for spec in ("800:-1:6", "-800:0x0202A9A8:6", "800:0x0202A9A8:-1"):
        with pytest.raises(ValueError) as e:
            mgba_boot.parse_pokes([spec])
        assert "non-negative" in str(e.value)


def test_ensure_env_reexecs_once_with_the_shim_preloaded(monkeypatch):
    if not os.path.exists(mgba_boot.SHIM):
        pytest.skip("needs the vendored mgba-shim.so")
    monkeypatch.setenv("LD_PRELOAD", "")
    seen = []
    monkeypatch.setattr(os, "execv", lambda exe, argv: seen.append((exe, argv)))
    mgba_boot.ensure_env()
    assert seen == [(sys.executable, [sys.executable] + sys.argv)]
    assert mgba_boot.SHIM in os.environ["LD_PRELOAD"]  # the marker for the second pass


def test_ensure_env_is_a_noop_when_the_marker_is_already_set(monkeypatch):
    # the external LD_PRELOAD=... invocations (AGENTS.md, qa_shots' subprocess rows) run
    # on this branch: no re-exec, and the child imports the bindings directly
    monkeypatch.setenv("LD_PRELOAD", os.path.join(mgba_boot.TOOLS, "mgba-build", "mgba-shim.so"))
    monkeypatch.setattr(os, "execv", lambda *a: pytest.fail("re-executed despite the marker"))
    mgba_boot.ensure_env()
    assert mgba_boot.TOOLS in sys.path
