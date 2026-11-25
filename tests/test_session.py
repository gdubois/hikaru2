"""The emulator-backed halves of the RE toolchain: Session cold boots, save-state
warps, and the sentinel mapper on real art. Skipped without the built ROM (rom/ is
gitignored) or the mGBA shim, like tests/test_text_patch.py."""
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))

ROM = "build/Hikaru no Go (English).gba"
if not (os.path.exists(ROM) and "LD_PRELOAD" in os.environ):
    pytest.skip("needs the built ROM and tools/mgba-build/mgba-shim.so (see tools/mgba_run.py)",
                allow_module_level=True)

from mgba_run import Session, plan_of  # noqa: E402
from sentinel import batches, color_indexes, hits, marks, paint  # noqa: E402


def test_cold_boot_reaches_the_options_labels():
    """The option screen boots to a real screen and PAL RAM holds the grey the
    sentinel paint renders as 24,24,24 (5-5-5 BGR value 0x6318)."""
    run = Session(ROM, plan_of("tools/routes/options.txt"))
    frame = next(run.run([5300], ["palette"]))
    colors = {tuple(px) for px in np.asarray(frame.image).reshape(-1, 3)}
    assert len(colors) > 30  # a real screen, not a black or blank one
    assert b"\x18c" in frame.memory["palette"]


def test_sentinel_maps_known_tile_windows_to_screen_boxes():
    """Four windows known (tools/sentinel.py on tools/routes/options.txt) to paint
    the option bars: each must come back as one tight tile box, not a screen smear."""
    windows = [0x3C2060, 0x3C2080, 0x3C20E0, 0x3C2160]
    plan = plan_of("tools/routes/options.txt")
    with open(ROM, "rb") as handle:
        rom = handle.read()
    os.makedirs("work/gfx", exist_ok=True)
    tmp = f"work/gfx/sentinel_test_{os.getpid()}.gba"

    def shoot(data: bytes) -> tuple[np.ndarray, bytes]:
        with open(tmp, "wb") as handle:
            handle.write(data)
        frame = next(Session(tmp, plan).run([5300], ["palette"]))
        return np.asarray(frame.image), frame.memory["palette"]

    base, _ = shoot(rom)
    group = batches(windows)[0]
    shot, palette = shoot(paint(rom, group))
    marked = marks(shot, base, color_indexes(palette))
    got = {hit.offset: hit for hit in hits(group, marked)}
    # Indices 1 and 4 (for 0x3C2060 and 0x3C2160) render as colours the option screen
    # already uses, so those two windows are dropped as ambiguous by design.
    assert set(got) == {0x3C2080, 0x3C20E0}, sorted(got)
    for hit in got.values():
        assert hit.px >= 32, hit
        x0, y0, x1, y1 = hit.box
        assert 64 <= y0 < y1 <= 120 and x1 - x0 <= 112, hit  # the bar band, one tile row


def test_save_state_warps_past_the_boot():
    """Loading save_states/free_play_main.ss0 shows the saved screen at once; the same
    frame count from a cold boot is still the boot logo."""
    loaded = next(Session(ROM, [(10, "-")], "save_states/free_play_main.ss0").run([10]))
    boot = next(Session(ROM, [(10, "-")]).run([10])).image
    assert np.asarray(loaded.image).tobytes() != np.asarray(boot).tobytes()
    colors = {tuple(px) for px in np.asarray(loaded.image).reshape(-1, 3)}
    assert len(colors) > 30
