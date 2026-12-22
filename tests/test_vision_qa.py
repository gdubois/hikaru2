"""The unbypassable vision rule, gated in pytest.

AGENTS.md "Vision proof is unbypassable" (user ruling 2026-12-18): every screen with a
flagged-issue history is inventoried in `docs/re/vision-screens.tsv`, and a text/graphics
change ships only when every inventory screen x frame x question carries a PASS LLM-vision
verdict for the current build ROM (`tools/vision_qa.py gate`). Code tests never replace the
vision read; these tests gate the machinery the rule rests on, not the verdicts themselves
(a verdict is a model answer, produced by `vision_qa judge|record`, never by pytest).

Covered: the inventory is well-formed and keeps the user-named screens on it; the gate
passes only on a matching build sha with every row true; stale/missing/failed verdicts
fail; results merge keeps the latest verdict per key.
"""
import json
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HERE, "..", "tools")
sys.path.insert(0, TOOLS)
import vision_qa as vq  # noqa: E402

# The user's own examples of screens that had issues raised against them.
USER_NAMED = {"name_entry_pill", "options_panel", "story_dialog_science"}


def _fake_inv(tmp_path):
    p = tmp_path / "inv.tsv"
    p.write_text("# hdr\n"
                 "alpha\ttools/routes/menu.txt\t10,20\t-\tq one;q two\thist\n"
                 "beta\ttools/routes/menu.txt\t30\t800:0x1:2\tq three\thist\n",
                 encoding="utf-8")
    return str(p)


def _results(tmp_path, verdicts, name="results.tsv"):
    p = tmp_path / name
    vq.write_results(verdicts, str(p))
    return str(p)


def test_inventory_wellformed_and_keeps_user_named_screens():
    rows = vq.load_inv()
    screens = {r["screen"] for r in rows}
    assert USER_NAMED <= screens
    for r in rows:
        assert r["frames"] and all(f > 0 for f in r["frames"])
        assert len(r["questions"]) >= 2, r["screen"]
        assert r["history"].strip()
        assert r["route"].startswith("tools/routes/")


def test_gate_passes_only_on_matching_sha_with_every_row_true(tmp_path):
    inv = _fake_inv(tmp_path)
    rom = tmp_path / "rom.gba"
    rom.write_bytes(b"x")
    sha = vq.sha1(str(rom))
    rows = vq.load_inv(inv)
    full = [(r["screen"], str(f), q, "true", "ok", "m", "http", sha, 1)
            for r in rows for f in r["frames"] for q in r["questions"]]
    ok, reasons = vq.gate(str(rom), _results(tmp_path, full), inv)
    assert ok, reasons
    # stale build sha: the sha lives in each row's rom_sha column, not in a call arg
    stale = [tuple("0" * 40 if i == 7 else v for i, v in enumerate(t)) for t in full]
    ok, reasons = vq.gate(str(rom), _results(tmp_path, stale, "stale.tsv"), inv)
    assert not ok and any("another build sha" in r for r in reasons)
    # a failed verdict
    bad = [list(t) for t in full]
    bad[0][3] = "false"
    ok, reasons = vq.gate(str(rom), _results(tmp_path, [tuple(t) for t in bad], "bad.tsv"), inv)
    assert not ok and any("verdict=false" in r for r in reasons)
    # a missing question
    ok, reasons = vq.gate(str(rom), _results(tmp_path, full[:-1], "miss.tsv"), inv)
    assert not ok and any("no vision verdict" in r for r in reasons)
    # an empty model name is not provenance
    nomodel = [list(t) for t in full]
    nomodel[0][5] = ""
    ok, reasons = vq.gate(str(rom), _results(tmp_path, [tuple(t) for t in nomodel], "nm.tsv"), inv)
    assert not ok


def test_parse_video_specs():
    assert vq.parse_video("-") is None
    assert vq.parse_video("100-200") == {"f0": 100, "f1": 200, "step": 25}
    assert vq.parse_video("100-200@10") == {"f0": 100, "f1": 200, "step": 10}
    for bad in ("100", "200-100", "a-b", "100-200@0x10"):
        with pytest.raises(ValueError):
            vq.parse_video(bad)


def test_load_inv_accepts_the_optional_video_column(tmp_path):
    inv = tmp_path / "inv.tsv"
    inv.write_text("alpha\ttools/routes/menu.txt\t10\t-\tq one\thist\t100-200@25\n"
                   "beta\ttools/routes/menu.txt\t20\t-\tq two\thist\n", encoding="utf-8")
    rows = vq.load_inv(str(inv))
    assert rows[0]["video"] == {"f0": 100, "f1": 200, "step": 25}
    assert rows[1]["video"] is None


def test_gate_requires_video_verdicts_when_row_declares_video(tmp_path):
    inv = tmp_path / "inv.tsv"
    inv.write_text("alpha\ttools/routes/menu.txt\t10\t-\tq one\thist\t100-200@25\n",
                   encoding="utf-8")
    rom = tmp_path / "rom.gba"
    rom.write_bytes(b"x")
    sha = vq.sha1(str(rom))
    still = [("alpha", "10", "q one", True, "ok", "m", "http", sha, 1)]
    ok, reasons = vq.gate(str(rom), _results(tmp_path, still), str(inv))
    assert not ok and any("video" in r and "no vision verdict" in r for r in reasons)
    full = still + [("alpha", "v100", "q one", True, "ok", "m", "http", sha, 1)]
    ok, reasons = vq.gate(str(rom), _results(tmp_path, full, "full.tsv"), str(inv))
    assert ok, reasons


def test_judge_reads_video_sequence_as_multiple_images(tmp_path):
    """The temporal read: one call per question with the sequence frames attached in
    order; stills keep their one-image calls. Verdict keys: stills by frame, sequence
    by v<clip start>."""
    import json as _json
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    seen = []

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            body = _json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            seen.append(len(body["messages"][0]["content"]))
            resp = _json.dumps({"choices": [{"message": {"content":
                '{"verdict": true, "note": "ok"}'}}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(resp)))
            self.end_headers()
            self.wfile.write(resp)

        def log_message(self, *a):
            pass

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        from PIL import Image
        shots = []
        for i in (1, 2):
            p = tmp_path / f"s{i}.png"
            Image.new("RGB", (240, 160)).save(p)
            shots.append({"frame": i, "path": str(p)})
        seq = []
        for i in range(3):
            p = tmp_path / f"v{i}.png"
            Image.new("RGB", (240, 160)).save(p)
            seq.append(str(p))
        manifest = {"rom_sha": "ab" * 20, "rows": [
            {"screen": "s", "route": "r", "frames": [1, 2],
             "shots": shots, "questions": ["q one?"],
             "video": {"clip": "c.mp4", "seq": seq, "f0": 100, "f1": 200, "step": 25}}]}
        p = str(tmp_path / "res.tsv")
        vq.judge(manifest["rows"], manifest,
                 "http://127.0.0.1:%d" % srv.server_address[1], None, "m", out=p)
        keys = {(r[0], r[1]) for r in vq.read_results(p)}
        assert {("s", "1"), ("s", "2"), ("s", "v100")} <= keys
        assert seen == [2, 2, 4]  # two stills (text+1 image), then the sequence (text+3)
    finally:
        srv.shutdown()


def test_gate_inert_without_a_build_but_still_reads_results(tmp_path):
    inv = _fake_inv(tmp_path)
    ok, reasons = vq.gate(str(tmp_path / "absent.gba"), str(tmp_path / "no.tsv"), inv)
    assert ok and reasons and "inert" in reasons[0]


def test_results_merge_latest_verdict_per_key_wins(tmp_path):
    p = str(tmp_path / "results.tsv")
    sha = "ab" * 20
    old = [("s", "1", "q", False, "cramped", "m1", "http", sha, 1)]
    vq.write_results(old, p)
    vq.write_results([("s", "1", "q", True, "fixed", "m2", "omp-judge", sha, 2),
                      ("s", "2", "q", True, "ok", "m2", "omp-judge", sha, 2)], p)
    # record() takes frames from JSON as ints; the file's are strings. The
    # merge must key on one shape, not die in sorted() on int-vs-str.
    vq.write_results([("s", 1, "q", True, "int frame", "m3", "omp-judge", sha, 3)], p)
    rows = vq.read_results(p)
    assert len(rows) == 2
    by = {r[0] + "@" + r[1]: r for r in rows}
    assert by["s@1"][3] == "true" and by["s@1"][4] == "int frame"
    assert by["s@1"][6] == "omp-judge"


def test_judge_hits_backend_and_records_verdicts(tmp_path):
    """The automation path end to end: judge() POSTs image+question to an
    OpenAI-compatible /chat/completions and records the parsed verdict."""
    import json as _json
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            body = _json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            img = body["messages"][0]["content"][1]["image_url"]["url"]
            assert img.startswith("data:image/png;base64,")
            assert "Question: q " in body["messages"][0]["content"][0]["text"]
            resp = _json.dumps({"choices": [{"message": {"content":
                '{"verdict": true, "note": "clean"}'}}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(resp)))
            self.end_headers()
            self.wfile.write(resp)

        def log_message(self, *a):
            pass

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        from PIL import Image
        shot = tmp_path / "s.png"
        Image.new("RGB", (240, 160)).save(shot)
        manifest = {"rom_sha": "ab" * 20, "rows": [
            {"screen": "s", "route": "r", "frames": [1],
             "shots": [{"frame": 1, "path": str(shot)}],
             "questions": ["q one?", "q two?"]}]}
        p = str(tmp_path / "res.tsv")
        vq.judge(manifest["rows"], manifest,
                 "http://127.0.0.1:%d/v1" % srv.server_port, "k", "m1", out=p)
        rows = vq.read_results(p)
        assert [r[2] for r in rows] == ["q one?", "q two?"]
        assert all(r[3] == "true" and r[5] == "m1" and r[6] == "http" for r in rows)
    finally:
        srv.shutdown()


def test_backend_precedence_flags_over_env_over_file(tmp_path, monkeypatch):
    envfile = tmp_path / "vision.env"
    envfile.write_text("LM_STUDIO_API_BASE=http://from-file:1/v1\n"
                       "LM_STUDIO_API_KEY=filekey\nVISION_MODEL=filemodel\n",
                       encoding="utf-8")
    monkeypatch.setattr(vq, "ENV_FILE", str(envfile))
    monkeypatch.delenv("LM_STUDIO_API_BASE", raising=False)
    monkeypatch.delenv("LM_STUDIO_API_KEY", raising=False)
    monkeypatch.delenv("VISION_MODEL", raising=False)

    class F:
        api_base = api_key = model = None
    f = F()
    base, key, model = vq.backend(f)
    assert (base, key, model) == ("http://from-file:1/v1", "filekey", "filemodel")
    monkeypatch.setenv("LM_STUDIO_API_BASE", "http://from-env:1/v1")
    base, _, _ = vq.backend(f)
    assert base == "http://from-env:1/v1"
    f.api_key = "flagkey"
    _, key, _ = vq.backend(f)
    assert key == "flagkey"