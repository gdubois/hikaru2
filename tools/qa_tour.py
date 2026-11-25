#!/usr/bin/env python3
"""QA tour: cold-boot every route that shows patched art, shot the stable frames,
one contact sheet per screen for the visual-QA reviewers (qa_gate.py).

    python3 tools/qa_tour.py [--rom "build/Hikaru no Go (English).gba"] [--out work/qa/tour]
    python3 tools/qa_tour.py --rom "rom/Hikaru no Go (Japan).gba" --out work/qa/tour_jp

Shot frames are the ones documented in docs/re/graphics.md for each screen; routes that
stale-land on another screen still produce shots, so a reviewer sees it. Run with
LD_PRELOAD=tools/mgba-build/mgba-shim.so.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from skill import SKILL  # noqa: E402
from mgba_run import Session, plan_of  # noqa: E402

# screen -> (route file or save_states/*.ss0, [shot frames])
SCREENS: dict[str, tuple[str, list[int]]] = {
    "boot": ("tools/routes/boot.txt", [150, 500]),      # KONAMI + KCEJ logos, all Latin
    "archive": ("tools/routes/archive.txt", [8300]),    # desk-room flythrough chrome
    "title": ("tools/routes/title.txt", [900, 1200]),
    "modes": ("tools/routes/modes.txt", [9900]),  # also the desk: no route opens the CRT map
    "hub": ("tools/routes/hub_desk.txt", [8300, 10000]),  # desk scene, glove on phone
    "name_entry": ("tools/routes/name_entry.txt", [4000, 6300]),
    "name_warn": ("tools/routes/name_warn.txt", [8400]),  # marquee message B
    "options": ("tools/routes/options.txt", [5300]),
    "crt_record": ("tools/routes/crt_record.txt", [8000, 9500]),  # RECORDS panel
    "record_games": ("tools/routes/record_games.txt", [10400]),   # GAMES page
    "record_details": ("tools/routes/record_details_keys.txt", [10400]),
    "match_setup": ("tools/routes/match_setup.txt", [11200]),
    "multiplayer": ("tools/routes/multiplayer.txt", [7970]),
    "freeplay": ("tools/routes/freeplay.txt", [13400, 13850]),
    "match_tabs": ("tools/routes/match_tabs.txt",
                   [15400, 16700, 18000, 19300, 20600, 21900]),
    # The ring's value cells (komi digits, handicap digits, NONE) are not on screen at
    # any frame above, so pad repaints are invisible to the battery - pass 45 shipped 17
    # rows and all 15 screens still read SAME. These are the settled per-value frames
    # proven in pass 43 (work/gfx/p43).
    "komi_values": ("tools/routes/match_komimap.txt", [15540, 18060]),
    "hcap_values": ("tools/routes/match_hcapmap.txt", [22260, 23520]),
    # Pass 47's whole page was invisible to the battery too - no route reached it.
    "beginner_page": ("tools/routes/beg_page.txt", [13000, 13400]),
    # Pass 58's in-match side panel: the `freeplay` row above is the mode's opening
    # screen, not the side panel - the 240-step route is the only thing that puts the
    # plate on screen. The rank-DOWN bubble (pass 56) has no entry because no shipped
    # route reaches its spawn gate; it is proven on a scratch ROM only (issue #1).
    "freeplay_panel": ("tools/routes/freeplay_side.txt", [41000]),
}

Sheet = tuple[str, str, list[int]]  # name, route, shot frames


def tour(only: list[str] | None = None) -> list[Sheet]:
    """Route/shot plan for the tour, restricted to the names in ONLY if given.

    Args:
        only: screen names to keep, or None for every screen in SCREENS.

    Returns:
        (name, route path, shot frames) for each screen to shoot.

    Raises:
        ValueError: if ONLY names a screen that is not in SCREENS.
    """
    if only is None:
        return [(name, route, shots) for name, (route, shots) in SCREENS.items()]
    unknown = sorted(set(only) - set(SCREENS))
    if unknown:
        raise ValueError(f"unknown screen(s): {', '.join(unknown)}")
    return [(name, SCREENS[name][0], SCREENS[name][1]) for name in only]


def sheet(directory: str) -> subprocess.CompletedProcess[str]:
    """Contact-sheet every PNG in DIRECTORY into DIRECTORY/sheet.png."""
    return subprocess.run(
        [sys.executable, os.path.join(SKILL, "scripts", "sheet.py"),
         directory, "--out", os.path.join(directory, "sheet.png"), "--div", "1"],
        capture_output=True, text=True, check=False)


def main() -> int:
    """Shoot every tour screen and build its contact sheet."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", default="build/Hikaru no Go (English).gba")
    ap.add_argument("--out", default="work/qa/tour")
    ap.add_argument("--only", help="comma list of screen names")
    args = ap.parse_args()
    failed = False
    for name, source, shots in tour(args.only.split(",") if args.only else None):
        out = os.path.join(args.out, name)
        os.makedirs(out, exist_ok=True)
        # routes are cold boots and prove the patched art; .ss0 states warp past
        # screens no key route reaches (frames then count from the state load)
        if source.endswith(".ss0"):
            run = Session(args.rom, [(max(shots), "-")], source)
        else:
            run = Session(args.rom, plan_of(source))
        for shot in run.run(shots):
            shot.image.save(os.path.join(out, f"f{shot.number:06d}.png"))
        done = sheet(out)
        print(f"{name:<12} {' '.join(f'f{f}' for f in shots)} "
              f"{done.stdout.strip() or done.stderr.strip()}", flush=True)
        if done.returncode:
            print(f"{name}: sheet.py failed", file=sys.stderr)
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
