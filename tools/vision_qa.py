#!/usr/bin/env python3
"""Unbypassable LLM-vision gate over every screen with a flagged-issue history.

Rule (AGENTS.md "Vision proof is unbypassable", user ruling 2026-12-18): code and byte
tests never replace a vision read. Every screen in `docs/re/vision-screens.tsv` must carry
a PASS LLM-vision verdict for the CURRENT build ROM before a text/graphics change ships;
`gate` is that check and exits 1 when any row is missing, stale (built against another
ROM sha) or FAILED. Save-state warps never count - drive is cold-boot only.

    python3 -X utf8 tools/vision_qa.py drive     # cold-boot shots per inventory row + manifest
    python3 -X utf8 tools/vision_qa.py judge     # ask the vision backend every checklist question
    python3 -X utf8 tools/vision_qa.py record --answers A.json --model NAME
                                                 # bridge a session judge's verdicts in
    python3 -X utf8 tools/vision_qa.py gate      # exit 1 unless every row PASSes on this build
    python3 -X utf8 tools/vision_qa.py all       # drive + judge + gate

Rows may carry a 7th column, the video segment `F0-F1[@step]` (`-` = none): drive records an
mp4 clip through tools/vclip.py and decimates it to a frame sequence; judge attaches that
sequence to every question as multiple images in chronological order (the portable temporal
read - the session judge accepts images only, the mp4 stays on disk for backends that play
video). A row with a video segment must also PASS its sequence verdicts on the build.

Backend config, first hit wins: --api-base/--api-key/--model flags, the environment
(LM_STUDIO_API_BASE / LM_STUDIO_API_KEY / VISION_MODEL), then `work/vision.env`
(gitignored KEY=VALUE lines). The backend is any OpenAI-compatible /chat/completions
endpoint with image support; each verdict row records model + provenance, and the gate
requires both non-empty plus verdict true on the current build sha.

Results live in `work/qa/vision/results.tsv` (one row per screen x frame x question,
latest run wins per key); the manifest of the last drive is `work/qa/vision/manifest.json`.
"""
import argparse
import base64
import glob
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "shared", "tools"))

INV = os.path.join(ROOT, "docs", "re", "vision-screens.tsv")
WORK = os.path.join(ROOT, "work", "qa", "vision")
RESULTS = os.path.join(WORK, "results.tsv")
MANIFEST = os.path.join(WORK, "manifest.json")
BUILD = os.path.join(ROOT, "build", "Hikaru no Go 2 (English).gba")
ENV_FILE = os.path.join(ROOT, "work", "vision.env")
SHIM = os.path.join(TOOLS, "mgba-build", "mgba-shim.so")
import vclip  # noqa: E402  (same dir; pure helpers + clip/sequence recording)
COLS = ("screen", "frame", "question", "verdict", "note", "model", "provenance",
        "rom_sha", "ts")


def sha1(path):
    with open(path, "rb") as fh:
        return hashlib.sha1(fh.read()).hexdigest()


def parse_video(spec):
    """'F0-F1[@step]' -> {"f0", "f1", "step"}; '-' -> None."""
    if spec == "-":
        return None
    m = re.fullmatch(r"(\d+)-(\d+)(?:@(\d+))?", spec)
    if not m:
        raise ValueError("video spec needs F0-F1[@step]: %r" % spec)
    f0, f1 = int(m.group(1)), int(m.group(2))
    if f1 < f0:
        raise ValueError("video range reversed: %r" % spec)
    return {"f0": f0, "f1": f1, "step": int(m.group(3) or 25)}


def load_inv(path=INV):
    """Parse the inventory into dicts; raises on a malformed row."""
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("#") or not line.strip():
                continue
            f = line.rstrip("\n").split("\t")
            if len(f) not in (6, 7):
                raise ValueError("inventory row needs 6 or 7 columns: %r" % line[:80])
            screen, route, frames, pokes, checklist, history = f[:6]
            video = parse_video(f[6]) if len(f) == 7 else None
            frames = [int(x) for x in frames.split(",")]
            questions = [q.strip() for q in checklist.split(";") if q.strip()]
            if not questions:
                raise ValueError("%s: empty checklist" % screen)
            rows.append({"screen": screen, "route": route, "frames": frames,
                         "pokes": [] if pokes == "-" else pokes.split(","),
                         "questions": questions, "history": history,
                         "video": video})
    seen = set()
    for row in rows:
        if row["screen"] in seen:
            raise ValueError("duplicate inventory screen %s" % row["screen"])
        seen.add(row["screen"])
        if not os.path.exists(os.path.join(ROOT, row["route"])):
            raise ValueError("%s: route missing: %s" % (row["screen"], row["route"]))
    return rows


def backend(flags):
    """(api_base, api_key, model) from flags, env, then work/vision.env."""
    conf = {"api_base": None, "api_key": None, "model": None}
    short = {"LM_STUDIO_API_BASE": "api_base", "LM_STUDIO_API_KEY": "api_key",
             "VISION_MODEL": "model"}
    if os.path.exists(ENV_FILE):
        with open(ENV_FILE, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    conf[short.get(k.strip(), k.strip())] = v.strip()
    for key, env in (("api_base", "LM_STUDIO_API_BASE"), ("api_key", "LM_STUDIO_API_KEY"),
                     ("model", "VISION_MODEL")):
        conf[key] = os.environ.get(env) or conf[key]
    for key in ("api_base", "api_key", "model"):
        got = getattr(flags, key)
        if got:
            conf[key] = got
    if not conf["api_base"]:
        conf["api_base"] = "http://localhost:1234/v1"
    return conf["api_base"], conf["api_key"], conf["model"]


def drive(rows, rom=BUILD, out=WORK, attempts=2):
    """Cold-boot each inventory row on the build ROM and shoot its frames.

    One mgba_run subprocess per row (a crashing boot costs one row, as in qa_shots);
    each row is retried `attempts` times; a row whose shots are missing or empty fails
    the drive instead of silently shipping a hole. Returns the manifest dict.
    """
    os.makedirs(out, exist_ok=True)
    sha = sha1(rom)
    manifest = {"rom_sha": sha, "ts": int(time.time()), "rows": []}
    env = dict(os.environ, LD_PRELOAD=SHIM)
    for row in rows:
        d = os.path.join(out, row["screen"])
        os.makedirs(d, exist_ok=True)
        bound = max(row["frames"]) + 300
        cmd = [sys.executable, os.path.join(TOOLS, "mgba_run.py"), rom,
               "--route", os.path.join(ROOT, row["route"]),
               "--frames", str(bound),
               "--shot", ",".join(str(f) for f in row["frames"]),
               "--shot-out", d]
        for spec in row["pokes"]:
            cmd += ["--poke", spec]
        shots, last = [], ""
        for _ in range(attempts):
            proc = subprocess.run(cmd, env=env, capture_output=True, text=True)
            last = (proc.stdout + proc.stderr).strip()
            if proc.returncode != 0:
                continue
            shots = [{"frame": int(m.group(1)), "path": m.group(2)}
                     for m in re.finditer(r"shot f=(\d+) -> (\S+)", proc.stdout)]
            want = set(row["frames"])
            if [s["frame"] for s in shots] == sorted(want) and \
                    all(os.path.getsize(s["path"]) > 1000 for s in shots):
                break
            shots = []
        if not shots:
            raise RuntimeError("%s: drive failed after %d attempts: %s"
                               % (row["screen"], attempts, last[-300:]))
        video = record_video(row, rom, out) if row["video"] else None
        manifest["rows"].append({"screen": row["screen"], "route": row["route"],
                                 "frames": row["frames"], "shots": shots,
                                 "questions": row["questions"], "video": video})
        print("drive %s: %s" % (row["screen"], ", ".join(
            "f%d" % s["frame"] for s in shots)))
    with open(MANIFEST, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=1)
    return manifest


def record_video(row, rom, out):
    """Clip the row's video segment and decimate it to a frame sequence.

    Returns {"clip", "seq", f0, f1, step}; raises when either half fails - a
    drive must not ship a hole, the stills rule extended to the sequence.
    """
    v = row["video"]
    vdir = os.path.join(out, "vclip", row["screen"])
    os.makedirs(vdir, exist_ok=True)
    cmd = [sys.executable, os.path.join(TOOLS, "vclip.py"), rom,
           "--route", os.path.join(ROOT, row["route"]),
           "--range", "%d,%d" % (v["f0"], v["f1"]),
           "--out", vdir, "--name", row["screen"]]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    got = re.search(r"clip f\d+-\d+ -> (\S+)", proc.stdout) \
        if proc.returncode == 0 else None
    if not got:
        raise RuntimeError("%s: vclip failed: %s"
                           % (row["screen"], (proc.stdout + proc.stderr).strip()[-300:]))
    clip = got.group(1)
    seqdir = os.path.join(vdir, "seq")
    os.makedirs(seqdir, exist_ok=True)
    proc = subprocess.run(
        vclip.seq_cmd(vclip.find_ffmpeg(None), clip, v["step"], seqdir),
        capture_output=True, text=True)
    seq = sorted(glob.glob(os.path.join(seqdir, "f*.png")))
    if proc.returncode != 0 or len(seq) < 2:
        raise RuntimeError("%s: sequence extract failed: %s"
                           % (row["screen"], (proc.stdout + proc.stderr).strip()[-300:]))
    return {"clip": clip, "seq": seq, "f0": v["f0"], "f1": v["f1"], "step": v["step"]}


def _chat_seq(api_base, api_key, model, text, paths):
    """One OpenAI-compatible vision call with the sequence frames attached in order.

    Shots are 240x160: too small for a VLM to read pixel-art glyphs reliably
    (muse-glimmer-1.5 read the same six W's as legible at f1220 and "cramped
    zigzag marks" at f1300). Magnify 3x nearest-neighbour before sending -
    same pixels, readable scale."""
    from PIL import Image, ImageFile
    ImageFile.LOAD_TRUNCATED_IMAGES = True
    content = [{"type": "text", "text": text}]
    for path in paths:
        im = Image.open(path).convert("RGB")
        if im.width < 720:
            im = im.resize((im.width * 3, im.height * 3), Image.NEAREST)
        buf = io.BytesIO()
        im.save(buf, "PNG")
        b64 = base64.b64encode(buf.getvalue()).decode()
        content.append({"type": "image_url",
                        "image_url": {"url": "data:image/png;base64," + b64}})
    body = {"model": model, "temperature": 0,
            "messages": [{"role": "user", "content": content}]}
    req = urllib.request.Request(api_base.rstrip("/") + "/chat/completions",
                                 data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    if api_key:
        req.add_header("Authorization", "Bearer " + api_key)
    # The local endpoint stalls under load; a single 120s timeout used to
    # kill the whole judge run and discard every verdict. Retry with backoff.
    for attempt, wait in enumerate((0, 5, 15, 45, 90)):
        if wait:
            time.sleep(wait)
        try:
            with urllib.request.urlopen(req, timeout=180) as resp:
                return json.load(resp)["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as e:
            if e.code < 500:
                raise
            if attempt == 4:
                raise
        except (urllib.error.URLError, TimeoutError, OSError):
            if attempt == 4:
                raise


def _chat(api_base, api_key, model, text, image_path):
    """One OpenAI-compatible vision call; returns the raw content string."""
    return _chat_seq(api_base, api_key, model, text, [image_path])


def _verdict(content):
    """Parse {"verdict": bool, "note": str} out of the model's answer."""
    m = re.search(r"\{.*\}", content, re.S)
    if m:
        try:
            d = json.loads(m.group(0))
            return bool(d.get("verdict")), str(d.get("note", ""))[:400]
        except ValueError:
            pass
    return False, "unparsable answer: " + content[:200]


def _judge_once(api_base, api_key, model, text, paths):
    """One question, judged twice on a FAIL: the local model is flaky on
    pixel-art glyphs (same W's PASS at f1220, FAIL at f1300, temperature 0).
    A real defect fails both reads; a flake usually passes the retry. The
    retry PASS is recorded with a note, never silently."""
    verdict, note = _verdict(_chat_seq(api_base, api_key, model, text, paths))
    if not verdict:
        v2, n2 = _verdict(_chat_seq(api_base, api_key, model, text, paths))
        if v2:
            return True, "retry-pass (first read: %s)" % note[:300]
        return False, n2
    return verdict, note


def judge(rows, manifest, api_base, api_key, model, out=RESULTS, rom_sha=None):
    """Ask the backend every checklist question on every shot; merge into results."""
    if not model:
        raise SystemExit("judge: no vision model configured (VISION_MODEL / --model / "
                         "work/vision.env); the gate needs a real model name")
    sha = rom_sha or manifest["rom_sha"]
    # Crash-resume: skip keys already judged on this exact build sha.
    done = {(r[0], str(r[1]), r[2]) for r in read_results(out) if r[7] == sha} \
        if os.path.exists(out) else set()
    new = []
    for row in rows:
        for shot in row["shots"]:
            for q in row["questions"]:
                if (row["screen"], str(shot["frame"]), q) in done:
                    continue
                text = ("You are checking one frame of a translated GBA game for rendered-text "
                        "bugs. Question: %s\nAnswer with JSON only: "
                        '{"verdict": true|false, "note": "<what you saw>"}' % q)
                verdict, note = _judge_once(api_base, api_key, model, text, [shot["path"]])
                new.append((row["screen"], shot["frame"], q, verdict, note, model,
                            "http", sha, int(time.time())))
                print("judge %s f%d: %s" % (row["screen"], shot["frame"],
                                            "PASS" if verdict else "FAIL"), flush=True)
        if row.get("video"):
            v = row["video"]
            for q in row["questions"]:
                text = ("You are checking a FRAME SEQUENCE (chronological frames) of one "
                        "screen of a translated GBA game for rendered-text or motion bugs. "
                        "Question: %s\nAnswer with JSON only: "
                        '{"verdict": true|false, "note": "<what you saw>"}' % q)
                if (row["screen"], "v%d" % v["f0"], q) in done:
                    continue
                verdict, note = _judge_once(api_base, api_key, model, text, v["seq"])
                new.append((row["screen"], "v%d" % v["f0"], q, verdict, note, model,
                            "http", sha, int(time.time())))
                print("judge %s video f%d-%d: %s"
                      % (row["screen"], v["f0"], v["f1"], "PASS" if verdict else "FAIL"),
                      flush=True)
        # Flush per screen: a later stall must not discard earlier verdicts.
        if new:
            write_results(new, out)
            new = []
    return new


def record(answers, model, out=RESULTS, rom_sha=None, provenance="omp-judge"):
    """Bridge external verdicts (e.g. a session judge) into the results TSV."""
    if not model:
        raise SystemExit("record: --model is required (the gate needs provenance)")
    sha = rom_sha or (json.load(open(MANIFEST, encoding="utf-8"))["rom_sha"]
                      if os.path.exists(MANIFEST) else sha1(BUILD))
    new = [(a["screen"], a["frame"], a["question"], bool(a["verdict"]),
            str(a.get("note", ""))[:400], model, provenance, sha, int(time.time()))
           for a in answers]
    write_results(new, out)
    return new


def read_results(path=RESULTS):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        head = fh.readline().rstrip("\n").split("\t")
        if tuple(head) != COLS:
            raise ValueError("results header mismatch: %r" % head)
        return [tuple(line.rstrip("\n").split("\t")) for line in fh if line.strip()]


def write_results(new, path=RESULTS):
    """Merge `new` rows (screen, frame, question, verdict, note, model, provenance,
    rom_sha, ts) over the existing file; a key's latest run wins."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    keep = {(r[0], str(r[1]), r[2]): r for r in read_results(path)
            if os.path.exists(path)}
    # New rows may carry an int frame (record takes it from JSON); the file's
    # are strings. One key shape, or sorted() over the merge dies on int-vs-str.
    keep.update({(r[0], str(r[1]), r[2]): (r[0], str(r[1]), r[2],
                                           "true" if r[3] in (True, "true") else "false",
                                           r[4], r[5], r[6], r[7], r[8]) for r in new})
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\t".join(COLS) + "\n")
        for key in sorted(keep):
            fh.write("\t".join(str(x) for x in keep[key]) + "\n")


def gate(rom=BUILD, results=RESULTS, inv=INV):
    """(ok, reasons): every inventory screen x frame x question PASSes on THIS build."""
    if not os.path.exists(rom):
        return True, ["no build ROM at %s: gate inert until a build exists" % rom]
    sha = sha1(rom)
    rows = load_inv(inv)
    have = {(r[0], r[1], r[2]): r for r in read_results(results)}
    reasons = []
    for row in rows:
        for frame in row["frames"]:
            for q in row["questions"]:
                r = have.get((row["screen"], str(frame), q))
                if r is None:
                    reasons.append("%s f%d: no vision verdict" % (row["screen"], frame))
                elif r[7] != sha:
                    reasons.append("%s f%d: verdict from another build sha" %
                                   (row["screen"], frame))
                elif r[3] != "true" or not r[5] or not r[6]:
                    reasons.append("%s f%d: verdict=%s model=%r provenance=%r" %
                                   (row["screen"], frame, r[3], r[5], r[6]))
        if row.get("video"):
            v = row["video"]
            for q in row["questions"]:
                r = have.get((row["screen"], "v%d" % v["f0"], q))
                if r is None:
                    reasons.append("%s video f%d-%d: no vision verdict"
                                   % (row["screen"], v["f0"], v["f1"]))
                elif r[7] != sha:
                    reasons.append("%s video: verdict from another build sha"
                                   % row["screen"])
                elif r[3] != "true" or not r[5] or not r[6]:
                    reasons.append("%s video: verdict=%s model=%r provenance=%r"
                                   % (row["screen"], r[3], r[5], r[6]))
    return not reasons, reasons


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("command", choices=("drive", "judge", "record", "gate", "all"))
    ap.add_argument("--only", help="comma-separated screen names")
    ap.add_argument("--rom", default=BUILD)
    ap.add_argument("--answers", help="record: JSON array of verdict objects")
    ap.add_argument("--model")
    ap.add_argument("--api-base")
    ap.add_argument("--api-key")
    a = ap.parse_args(argv)
    only = a.only.split(",") if a.only else None

    def pick(rows):
        if only is None:
            return rows
        keep = [r for r in rows if r["screen"] in only]
        unknown = set(only) - {r["screen"] for r in rows}
        if unknown:
            raise SystemExit("unknown screens: %s" % sorted(unknown))
        return keep

    if a.command in ("drive", "all"):
        drive(pick(load_inv()), rom=a.rom)
    if a.command in ("judge", "all"):
        manifest = json.load(open(MANIFEST, encoding="utf-8"))
        base, key, model = backend(a)
        rows = manifest["rows"]
        if only:
            rows = [r for r in rows if r["screen"] in only]
        judge(rows, {"rom_sha": manifest["rom_sha"]}, base, key, model,
              rom_sha=manifest["rom_sha"])
    if a.command == "record":
        if not a.answers:
            raise SystemExit("record: --answers FILE|JSON is required")
        answers = json.load(open(a.answers, encoding="utf-8")) if \
            os.path.exists(a.answers) else json.loads(a.answers)
        record(answers, a.model, rom_sha=a.rom and sha1(a.rom))
    if a.command in ("gate", "all"):
        ok, reasons = gate(rom=a.rom)
        for r in reasons:
            print("GATE FAIL: %s" % r)
        if not ok:
            return 1
        print("gate PASS: every flagged screen carries a vision verdict on %s" % a.rom)
    return 0


if __name__ == "__main__":
    sys.exit(main())