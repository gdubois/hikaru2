"""Save an mGBA state at one frame of a route, to warp QA straight into a mid-game screen.

Frames then count from the state load, so iterating on one screen costs milliseconds
instead of replaying the route. States freeze RAM, not the ROM: rerun this after any
code, font or graphics change.

    python3 tools/mgba_state.py "build/Hikaru no Go (English).gba" \
        --route tools/routes/freeplay.txt --shot 13850 --out save_states/free_play_main.ss0
"""
import argparse
import os
import sys

from mgba_run import Session, plan_of


def main() -> int:
    """Boot ROM, follow ROUTE, write a state at SHOT, then prove it reloads."""
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--route", required=True)
    ap.add_argument("--shot", type=int, required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    session = Session(args.rom, plan_of(args.route))
    frame = next(session.run([args.shot]), None)
    if frame is None:
        print(f"{args.route}: never reached frame {args.shot}", file=sys.stderr)
        return 1
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    session.save_state(args.out)

    # Prove the state: reload it, run one frame, compare with the routed frame.
    reloaded = next(Session(args.rom, [(1, "-")], args.out).run([1]))
    same = reloaded.image.tobytes() == frame.image.tobytes()
    print(f"{args.out}: frame {args.shot} of {args.route}, "
          f"{'reloads identically' if same else 'DIFFERS after reload'}")
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main())
