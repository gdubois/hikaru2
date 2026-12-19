#!/usr/bin/env python3
"""Logic tests for tools/vclip.py - the pure helpers, no emulator needed."""
import os
import sys

import pytest

TOOLS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools")
sys.path.insert(0, TOOLS)

import vclip  # noqa: E402


def test_parse_range_accepts_ascending_pair():
    assert vclip.parse_range("1100,1300") == (1100, 1300)
    assert vclip.parse_range("7,7") == (7, 7)


@pytest.mark.parametrize("spec", ["1100", "1,2,3", "0,10", "-1,10", "1300,1100", "a,b"])
def test_parse_range_rejects_malformed(spec):
    with pytest.raises(ValueError):
        vclip.parse_range(spec)


def test_pad_idle_appends_only_past_the_route_end():
    plan = [(100, "a"), (50, "-")]
    assert vclip.pad_idle(plan, 120) == plan  # inside the route: untouched copy
    padded = vclip.pad_idle(plan, 200)
    assert padded == [(100, "a"), (50, "-"), (50, "-")]
    assert plan == [(100, "a"), (50, "-")]  # the caller's list is never mutated


def test_find_ffmpeg_honours_explicit_then_env(monkeypatch, tmp_path):
    fake = tmp_path / "ffmpeg"
    fake.write_text("#!/bin/sh\n")
    assert vclip.find_ffmpeg(str(fake)) == str(fake)
    monkeypatch.setenv("VISION_FFMPEG", str(fake))
    assert vclip.find_ffmpeg() == str(fake)
    monkeypatch.setenv("VISION_FFMPEG", str(tmp_path / "missing"))
    with pytest.raises(RuntimeError):
        vclip.find_ffmpeg()


def test_ffmpeg_cmd_is_rawvideo_to_h264():
    cmd = vclip.ffmpeg_cmd("/bin/ff", 480, 320, 30, "out.mp4")
    assert cmd[0] == "/bin/ff"
    joined = " ".join(cmd)
    assert "-f rawvideo -s 480x320 -pix_fmt rgb24 -r 30 -i -" in joined
    assert "-c:v libx264 -pix_fmt yuv420p" in joined


def test_seq_cmd_decimates_with_the_ffmpeg9_flag():
    cmd = vclip.seq_cmd("/bin/ff", "c.mp4", 25, "out")
    assert cmd[0] == "/bin/ff"
    assert "-fps_mode" in cmd and "passthrough" in cmd
    assert "select='not(mod(n\\,25))'" in cmd
    with pytest.raises(ValueError):
        vclip.seq_cmd("/bin/ff", "c.mp4", 0, "out")


def test_clip_name_defaults_to_route_and_range():
    assert vclip.clip_name("tools/routes/name_entry_type.txt", 1100, 1300) == \
        "name_entry_type_f1100-1300.mp4"
    assert vclip.clip_name("r.txt", 1, 2, name="cursor") == "cursor.mp4"