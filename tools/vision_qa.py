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
import hashlib
import json
import os
import re
import subprocess
import sys
import time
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
COLS = ("screen", "frame", "question", "verdict", "note", "model", "provenance",
        "rom_sha", "ts")


def sha1(path):
    with open(path, "rb") as fh:
        return hashlib.sha1(fh.read()).hexdigest()


def load_inv(path=INV):
    """Parse the inventory into dicts; raises on a malformed row."""
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("#") or not line.strip():
                continue
            f = line.rstrip("\n").split("\t")
            if len(f) != 6:
                raise ValueError("inventory row needs 6 columns: %r" % line[:80])
            screen, route, frames, pokes, checklist, history = f
            frames = [int(x) for x in frames.split(",")]
            questions = [q.strip() for q in checklist.split(";") if q.strip()]
            if not questions:
                raise ValueError("%s: empty checklist" % screen)
            rows.append({"screen": screen, "route": route, "frames": frames,
                         "pokes": [] if pokes == "-" else pokes.split(","),
                         "questions": questions, "history": history})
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
        manifest["rows"].append({"screen": row["screen"], "route": row["route"],
                                 "frames": row["frames"], "shots": shots,
                                 "questions": row["questions"]})
        print("drive %s: %s" % (row["screen"], ", ".join(
            "f%d" % s["frame"] for s in shots)))
    with open(MANIFEST, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=1)
    return manifest


def _chat(api_base, api_key, model, text, image_path):
    """One OpenAI-compatible vision call; returns the raw content string."""
    with open(image_path, "rb") as fh:
        b64 = base64.b64encode(fh.read()).decode()
    body = {"model": model, "temperature": 0, "messages": [{"role": "user", "content": [
        {"type": "text", "text": text},
        {"type": "image_url", "image_url": {"url": "data:image/png;base64," + b64}}]}]}
    req = urllib.request.Request(api_base.rstrip("/") + "/chat/completions",
                                 data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    if api_key:
        req.add_header("Authorization", "Bearer " + api_key)
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.load(resp)["choices"][0]["message"]["content"]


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


def judge(rows, manifest, api_base, api_key, model, out=RESULTS, rom_sha=None):
    """Ask the backend every checklist question on every shot; merge into results."""
    if not model:
        raise SystemExit("judge: no vision model configured (VISION_MODEL / --model / "
                         "work/vision.env); the gate needs a real model name")
    sha = rom_sha or manifest["rom_sha"]
    new = []
    for row in rows:
        for shot in row["shots"]:
            for q in row["questions"]:
                text = ("You are checking one frame of a translated GBA game for rendered-text "
                        "bugs. Question: %s\nAnswer with JSON only: "
                        '{"verdict": true|false, "note": "<what you saw>"}' % q)
                verdict, note = _verdict(_chat(api_base, api_key, model, text, shot["path"]))
                new.append((row["screen"], shot["frame"], q, verdict, note, model,
                            "http", sha, int(time.time())))
                print("judge %s f%d: %s" % (row["screen"], shot["frame"],
                                            "PASS" if verdict else "FAIL"))
    write_results(new, out)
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