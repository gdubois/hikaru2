#!/usr/bin/env python3
"""QA tour: cold-boot every proven game-2 route, shot the stable frames,
one contact sheet per screen for the visual-QA reviewers (qa_shots.py reads the same table).

    python3 tools/qa_tour.py [--rom "build/Hikaru no Go 2 (English).gba"] [--out work/qa/tour]
    python3 tools/qa_tour.py --rom "rom/Hikaru no Go 2 (Japan).gba" --out work/qa/tour_jp

Shot frames are the stable frames proven in each route file's header and re-read from the
contact sheets (work/qa/tour_jp). Routes that stale-land on another screen still produce
shots, so a reviewer sees it. A screen whose route needs a RAM poke carries "frame:addr:value"
specs (same form as mgba_run.py --poke), applied right after that frame; the runner idles
past a route's last keypress when a shot trails it.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools"))
from skill import SKILL  # noqa: E402
from mgba_run import Session, plan_of  # noqa: E402
from mgba_env import parse_pokes  # noqa: E402  (the shared boot seam's poke grammar)

# screen -> (route file, [shot frames], [--poke specs])
SCREENS: dict[str, tuple[str, list[int], list[str]]] = {
    # KONAMI splash + what follows it cold (the boot.txt A at f360 is game 1's; it only
    # clears the splash here - AGENTS.md)
    "boot": ("tools/routes/boot.txt", [120, 330], []),
    "title": ("tools/routes/title.txt", [4100, 4600], []),  # card up by f4100, holds f4650
    "name_entry": ("tools/routes/name_entry.txt", [900, 1015], []),  # f1015 proven byte-size
    "name_entry_female": ("tools/routes/name_entry_female.txt", [1060], []),  # GIRL pill state, pass 31
    "survival_course": ("tools/routes/survival_course.txt", [4600], ["800:0x0202A9A8:6"]),  # COURSES select, pass 30
    "survival_game": ("tools/routes/survival_game.txt", [5450, 6250, 7200], ["800:0x0202A9A8:6"]),  # pre-match bubble, chatter, goban
    "campaign_story": ("tools/routes/campaign_story.txt", [4720], ["800:0x0202A9A8:6"]),  # first cold story bubble, pass 34
    "menu": ("tools/routes/menu.txt", [1700, 2100], ["800:0x0202A9A8:6"]),  # menu up by f1600
    # name-entry skipped by the phase poke (route header carries the exact spec)
    "menu_warp": ("tools/routes/warp_menu.txt", [1100], ["800:0x0202A9A8:6"]),
    "mgmt": ("tools/routes/mgmt.txt", [2100], ["800:0x0202A9A8:6"]),  # マネージメント submenu, fresh SRAM
    "rankrec": ("tools/routes/rankrec.txt", [2450], ["800:0x0202A9A8:6"]),  # 成績管理
    "options": ("tools/routes/options.txt", [2550], ["800:0x0202A9A8:6"]),  # オプション
    # rename confirm dialog (Change your name / Is that OK?, settled f2750, pass-158
    # pointer-word layout); the bad-rename savestate regression row
    "rename_confirm": ("tools/routes/rename_confirm.txt", [2750], ["800:0x0202A9A8:6"]),
    # typed name in the pill (route types 'bb99'): proves the narrow-atlas pill
    # synthesis (pass 217 + stager-cracked rewrite); the bad-pill-render row
    "name_entry_typed": ("tools/routes/name_native_mmwwaa.txt", [1399], []),
    "champion": ("tools/routes/champion.txt", [2200], ["800:0x0202A9A8:6"]),  # キャンペーンモード entry
    "freeplay": ("tools/routes/freeplay.txt", [2200], ["800:0x0202A9A8:6"]),  # フリー対局モード entry
    "server": ("tools/routes/server.txt", [2200], ["800:0x0202A9A8:6"]),  # サーバイバルモード entry
    # inside フリー対局: the match itself (its setup screens, the start dialogue, the live
    # goban), the SELECT action menu, resign (投了) and interrupt (中断) back out of a match
    "freeplay_game": ("tools/routes/freeplay_game.txt", [1900, 2350, 2600, 2800, 3100, 4700, 5000, 5450, 6200], ["800:0x0202A9A8:6"]),
    # the VS-board W / D counter labels (pass 81) live on the opponent-select board only
    "freeplay_counters": ("tools/routes/freeplay_game.txt", [1900], ["800:0x0202A9A8:6"]),
    # the nigiri parity pill (奇数 -> ODD, pass 82) is on screen only inside the black/white
    # animation, so it needs a row of its own ending at f3550
    "freeplay_nigiri": ("tools/routes/freeplay_game.txt", [3550], ["800:0x0202A9A8:6"]),
    "freeplay_menu": ("tools/routes/freeplay_menu.txt", [6300, 6600, 6900], ["800:0x0202A9A8:6"]),
    "freeplay_resign": ("tools/routes/freeplay_resign.txt", [6700, 7000, 7400, 7800], ["800:0x0202A9A8:6"]),
    "freeplay_quit": ("tools/routes/freeplay_quit.txt", [7200, 7500, 8100], ["800:0x0202A9A8:6"]),
    # the 中断 status badge (HG02 pair 0xEDC5A8 -> OPEN, pass 76) is on screen at f7500, but
    # the battery compares only a row's last shot, so the badge needs its own row
    "freeplay_badge": ("tools/routes/freeplay_quit.txt", [7500], ["800:0x0202A9A8:6"]),
    # the in-match options panel (SELECT -> down*4 -> オプション at f7402, pass 80): the only
    # unpainted word there was the title plate 対局オプション設定 -> Game options; f7900 settled
    "freeplay_options": ("tools/routes/freeplay_options.txt", [7900], ["800:0x0202A9A8:6"]),
    # the stone-collection screens behind マネージメント -> 碁石コレクション (all baked art;
    # the EFFECT EDITOR's 8-cell FX name list is empty on a fresh save - pass-14)
    "collection": ("tools/routes/collection.txt", [2400, 3450, 3600, 5700], ["800:0x0202A9A8:6"]),
    # the campaign story and its tutorial (blue-bubble dialogue, the practice goban, the
    # lesson label box, the purple commentary bubble) - story text shipped EN via the
    # overlay; dialogue proven on screen pass 34
    "campaign_tutorial": ("tools/routes/campaign_tutorial.txt", [4760, 12040, 14640, 17760, 4000], ["800:0x0202A9A8:6"]),
    # the problem-course quiz at the end of the tutorial: 39 'a' presses walk
    # lesson 1-1's content into the A-C question (0x783220); f32000 is stable
    # idle after full reveal (probe work/qa/quizprobe/r39, pass 120)
    "campaign_quiz": ("tools/routes/campaign_tutorial.txt", [32000], ["800:0x0202A9A8:6"]),
}

Sheet = tuple[str, str, list[int], list[str]]  # name, route, shot frames, poke specs


def tour(only: list[str] | None = None) -> list[Sheet]:
    """Route/shot plan for the tour, restricted to the names in ONLY if given.

    Args:
        only: screen names to keep, or None for every screen in SCREENS.

    Returns:
        (name, route path, shot frames, poke specs) for each screen to shoot.

    Raises:
        ValueError: if ONLY names a screen that is not in SCREENS.
    """
    if only is None:
        return [(name, route, shots, pokes)
                for name, (route, shots, pokes) in SCREENS.items()]
    unknown = sorted(set(only) - set(SCREENS))
    if unknown:
        raise ValueError(f"unknown screen(s): {', '.join(unknown)}")
    return [(name, *SCREENS[name]) for name in only]


def sheet(directory: str) -> subprocess.CompletedProcess[str]:
    """Contact-sheet every PNG in DIRECTORY into DIRECTORY/sheet.png."""
    return subprocess.run(
        [sys.executable, os.path.join(SKILL, "scripts", "sheet.py"),
         directory, "--out", os.path.join(directory, "sheet.png"), "--div", "1"],
        capture_output=True, text=True, check=False)


def main() -> int:
    """Shoot every tour screen and build its contact sheet."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", default="build/Hikaru no Go 2 (English).gba")
    ap.add_argument("--out", default="work/qa/tour")
    ap.add_argument("--only", help="comma list of screen names")
    args = ap.parse_args()
    failed = False
    for name, source, shots, pokes in tour(args.only.split(",") if args.only else None):
        out = os.path.join(args.out, name)
        os.makedirs(out, exist_ok=True)
        plan = plan_of(source)
        poked: dict[int, list[tuple[int, int]]] = {}
        for fr, addr, val, _w in parse_pokes(pokes):  # the mgba_run --poke form
            poked.setdefault(fr, []).append((addr, val))
        want = sorted(set(shots) | set(poked))
        idle = want[-1] - sum(span for span, _ in plan)
        if idle > 0:
            plan.append((idle, "-"))  # shots may trail the route's last keypress
        run = Session(args.rom, plan)
        for fr in run.run(want):
            for addr, val in poked.get(fr.number, ()):
                run.poke32(addr, val)
            if fr.number in shots:
                fr.image.save(os.path.join(out, f"f{fr.number:06d}.png"))
        done = sheet(out)
        print(f"{name:<15} {' '.join(f'f{f}' for f in shots)} "
              f"{done.stdout.strip() or done.stderr.strip()}", flush=True)
        if done.returncode:
            print(f"{name}: sheet.py failed", file=sys.stderr)
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
