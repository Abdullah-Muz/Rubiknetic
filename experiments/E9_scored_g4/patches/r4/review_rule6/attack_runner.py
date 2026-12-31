"""Reviewer's attacks on Y9 (run.py, unfinished last line). In the trial state: see REVIEW_R4.md, section 'Reading of Y7 to Y10'."""
import json, sys, re
from pathlib import Path
ROOT = Path.cwd(); sys.path[:0] = [str(ROOT), str(ROOT / "tests"), str(ROOT / "tools")]
import pytest
import test_scored_g4_runner as T
from test_scored_g4_runner import R, _setup, _arts, _integrity, make_exec, ENV
import verify_g4 as V4
from test_scored_g4_runner import _no_sleep, _restore_thread_env  # noqa: F401
P = lambda *a: print("\n@@", *a, end="")
KW = dict(check_git=False, mem_available=lambda: 64.0, find_workers=lambda o: [], in_process=True)
def go(out, doc, root, **k):
    log = []; k = {"log": log.append, "executor": make_exec(), **KW, **k}
    try: return R.execute(out, doc, "abc", ENV, "abc", arts=_arts(root, doc), **k), log
    except (R.Refusal, R.Interrupted) as e: return f"{type(e).__name__}: {str(e)[:150]!r}", log
def begun(tmp_path, n=3, after=2):
    root, raw, doc = _setup(tmp_path, n=n); out = tmp_path / "run/results"
    go(out, doc, root, stop_after=after, kill=lambda: None); return root, raw, doc, out

def test_finished_tour_again(tmp_path):
    root, raw, doc, out = begun(tmp_path); led = out / "LEDGER.txt"; last = json.loads(led.read_text().splitlines()[-1]); rec = R.record_path(out, (last["exp"], last["tid"]))
    keep = {p: p.read_bytes() for p in rec.parent.glob(f"*{last['tid']}*")}
    for p in keep: p.unlink()                                                                  # the finished tour is taken away
    P("P1 record deleted, ledger untouched:", go(out, doc, root)[0])
    led.write_bytes(led.read_bytes()[:-1])                                                     # and the last line end
    r, log = go(out, doc, root); P("P1 record deleted AND the last line end removed (one byte):", r, [x for x in log if x.startswith("RECORD")])
    P("P1 integrity afterwards:", _integrity(out, raw, root)[:2]); P("P1 what the STARTS line says:", R.read_lines(out / "STARTS.txt")[-1].get("set_aside"))

def test_record_changed(tmp_path):
    root, raw, doc, out = begun(tmp_path); led = out / "LEDGER.txt"; last = json.loads(led.read_text().splitlines()[-1]); rec = R.record_path(out, (last["exp"], last["tid"]))
    d = json.loads(rec.read_text()); d["made_up"] = 1; rec.write_text(json.dumps(d))
    P("P2 record changed, ledger untouched:", go(out, doc, root)[0]); led.write_bytes(led.read_bytes()[:-1])
    P("P2 record changed, last line end removed; the cut line still names the old checksum:", go(out, doc, root)[0], _integrity(out, raw, root)[:2])

def test_start_cap(tmp_path):
    root, raw, doc = _setup(tmp_path, n=3); out = tmp_path / "run/results"
    def low(trial, calls, cls): cls.started = True; raise MemoryError('x')
    for _ in range(6): go(out, doc, root, executor=make_exec(low))
    st = out / "STARTS.txt"; P("P3 starts:", len(R.read_lines(st)), "seventh:", go(out, doc, root)[0])
    st.write_bytes(st.read_bytes()[:-1]); P("P3 last line end removed, seventh:", go(out, doc, root)[0], "starts now", len(R.read_lines(st)), "integrity", _integrity(out, raw, root)[:2])

def test_second_cut(tmp_path, monkeypatch):
    root, raw, doc, out = begun(tmp_path); led = out / "LEDGER.txt"; led.write_bytes(led.read_bytes()[:-9]); real = R._append_line
    def dies(p, o): raise KeyboardInterrupt
    monkeypatch.setattr(R, "_append_line", dies)
    with pytest.raises(KeyboardInterrupt): go(out, doc, root)
    monkeypatch.setattr(R, "_append_line", real); r = go(out, doc, root)[0]
    P("P4 power cut between the cutting and the STARTS line; then resumed:", r, "| STARTS names it:", any("set_aside" in s for s in R.read_lines(out / "STARTS.txt")), "| kept:", [p.name for p in (out.parent / "set_aside").iterdir()])

@pytest.mark.parametrize("name", ["LEDGER.txt", "STARTS.txt"])
def test_second_judge(tmp_path, name):
    root, raw, doc, out = begun(tmp_path); f = out / name; b = f.read_bytes(); f.write_bytes(b[:-9] if name == "LEDGER.txt" else b + b'{"k": 2, "t'); go(out, doc, root)
    tf = tmp_path / "trials.json"; tf.write_text(json.dumps(raw)); run = V4.check_run(root, out, tf, False); P(f"P5 {name} cut and resumed: second judge invalid:", run["invalid"], "integrity:", _integrity(out, raw, root)[:2])

def test_old_ledger_without_end_is_complete(tmp_path):
    root, raw, doc, out = begun(tmp_path); led = out / "LEDGER.txt"; led.write_bytes(led.read_bytes()[:-1]); n = len(json.loads("[" + ",".join(led.read_text().splitlines()) + "]"))
    r, log = go(out, doc, root); P("P6 line complete, only the line end missing: lines before", n, "after", len(R.read_lines(led)), "result", r, "flown", len([x for x in log if x.startswith("RECORD")]), _integrity(out, raw, root)[:2])

def test_run_py_has_no_rule6():
    src = Path(R.__file__).read_text(); P("L1 run.py mentions INTERRUPTIONS.txt:", "INTERRUPTIONS" in src, "scored_logs:", "scored_logs" in src)

def test_the_whole_line_removed(tmp_path):
    root, raw, doc, out = begun(tmp_path); led = out / "LEDGER.txt"; b = led.read_bytes().splitlines(keepends=True); last = json.loads(b[-1])
    for p in R.record_path(out, (last["exp"], last["tid"])).parent.glob(f"*{last['tid']}*"): p.unlink()
    led.write_bytes(b"".join(b[:-1])); r, log = go(out, doc, root); P("P7 record and the WHOLE last ledger line removed (possible with and without Y9):", r, _integrity(out, raw, root)[:2])
