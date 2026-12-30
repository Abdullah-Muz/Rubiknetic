"""Second reading: new attacks on Y7, Y9, Y11 (verdict.py, run.py, selfcheck.py). Copy to tests/ of the finished state; pytest -s."""
import json, re, sys
from pathlib import Path
ROOT = Path.cwd(); sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
import pytest
import test_g4_verdict as T
from test_g4_verdict import V, R, I, S, _decided, _rerun, _log, _cause, _broken, STATED, ENV, make_exec, TB, STOP, T0
OK = "outside | the operator's word"
def say(name, out, kw, **more):
    try: r = V.verdict(out, **kw, **more); print(f"\n@@ {name}: {r['status']}{' final' if r['final'] else ''} | failed {r['rule6']['failed']} open {[x[:110] for x in r['rule6']['open']]}" + ("" if r["status"] != "INVALID" else " | " + str(r.get("problems"))[:260]), end="")
    except Exception as e: print(f"\n@@ {name}: raises {type(e).__name__}: {str(e)[:160]}", end=""); return None
    return r
def raw_run(tmp_path, monkeypatch, n=3, cut=2):
    root, raw, out = T._run(tmp_path, n=n, mode="scored", executor=make_exec(interrupt_seed=cut) if cut else make_exec())
    doc = R.load_trials(raw, plan_root=root); arts = {"model.xml": R._sha((root / "model.xml").read_bytes()), **doc["plan_hashes"]}
    tf = tmp_path / "scored_trials.json"; tf.write_text(json.dumps(raw)); T._decide_all(monkeypatch)
    kw = {**T._kw(root, raw, mode="scored", list_rules=T._rules(n_clean=n)), "registered": None, "trials_file": tf}
    go = lambda ex=None: R.execute(out, doc, "abc", ENV, "abc", executor=ex or make_exec(), arts=arts, check_git=False, log=lambda s: None, in_process=True, mem_available=lambda: 64.0, find_workers=lambda o: [])
    return out, kw, go
def lg(out, k, text): (out.parent / V.LOGS_DIRNAME / f"start{k}.log").write_text(f"launch {k} {T0} boot b\n{text}")

def test_n1_spare(tmp_path, monkeypatch):
    out, kw, go = raw_run(tmp_path, monkeypatch); go(); _rerun(out); _rerun(out, key="G4-1/tour_s2")
    lg(out, 1, "start 1: commit abc\nstart1 exit 137\n"); lg(out, 2, ""); _cause(out, f"start 1: {OK}", f"start 2: {OK}")
    say("N1 start2.log cut off right after the launch line (outside); line 2 of STARTS.txt is ANOTHER start, begun by hand without a log, how it ended nobody says", out, kw)
    lg(out, 2, "start2 exit 137\n"); say("N1 the same, start2.log has its exit line", out, kw)

def test_n2_shutdown_tracebacks(tmp_path, monkeypatch):
    out, kw = _decided(tmp_path, monkeypatch); _rerun(out); _cause(out, f"start 1: {OK}")
    ign = "Exception ignored in: <function Pool.__del__ at 0x7f>\n"
    _log(out, 1, TB + "KeyError: 'x'\n" + ign + TB + "BrokenPipeError: [Errno 32] Broken pipe\nstart1 exit 1"); say("N2a our own KeyError, then an ignored BrokenPipeError while closing down, word 'outside'", out, kw)
    _log(out, 1, TB + "OSError: [Errno 28] No space left on device\n" + ign + TB + "AttributeError: 'NoneType' object has no attribute 'x'\nstart1 exit 1"); say("N2b disk full (outside), then an ignored AttributeError while closing down", out, kw)
    sp = "Traceback (most recent call last):\n  File \"<string>\", line 1, in <module>\n  File \"/usr/lib/python3.12/multiprocessing/spawn.py\", line 122, in spawn_main\n"
    for e in ("EOFError: Ran out of input", "_pickle.UnpicklingError: pickle data was truncated"): _log(out, 1, sp + e); say(f"N2c window closed / program killed while a worker was being started: the worker's own last words '{e}', no exit line", out, kw)
    _log(out, 1, STOP % "RuntimeError: can't start new thread"); say("N2d no thread could be made (machine full), word 'outside'", out, kw)
    _log(out, 1, "Exception in thread QueueManager:\n" + TB + "ValueError: a bug\ncomplete: 3 records\nstart1 exit 0"); r = say("N2e a thread of our own died of a ValueError, the run went on and ended with exit 0", out, kw); print(" | in the report:", "ValueError" in V.report(r), end="")

def test_n3_rerun_crash_after_the_tour(tmp_path, monkeypatch):
    out, kw = _decided(tmp_path, monkeypatch); real = S._compare_in_memory
    def bad(*a, **k): raise KeyError("a bug of ours")
    monkeypatch.setattr(S, "_compare_in_memory", bad)
    try: _rerun(out)
    except Exception as e: print(f"\n@@ N3 re-run breaks off while comparing: {type(e).__name__}; log:", [(x["event"], x.get("error")) for x in V.read_selfcheck_log(V.selfcheck_dir(out))[0]], end="")
    monkeypatch.setattr(S, "_compare_in_memory", real); _rerun(out); say("N3 nothing said", out, kw); _cause(out, f"rerun 1: {OK}"); say("N3 word 'outside'", out, kw)

def test_n4_look_before_resume(tmp_path, monkeypatch):
    out, kw, go = raw_run(tmp_path, monkeypatch); lg(out, 1, "start 1: commit abc\n"); _cause(out, f"start 1: {OK}")
    say("N4 a look at the run after the power cut, before the resume", out, kw)
    d = out / "G4-1"; print("\n@@ N4 files:", sorted(x.name for x in d.iterdir()), end="")
    npz = next(d.glob("tour_s1.*.npz"), None)
    if npz:
        (d / npz.name.replace("tour_s1", "tour_s2")).write_bytes(npz.read_bytes()[:50]); say("N4 the cut fell while the files of tour 2 were written (an array without its record)", out, kw)
        (d / npz.name.replace("tour_s1", "tour_s2")).unlink()
    led = out / I.LEDGER; b = led.read_bytes(); led.write_bytes(b"".join(b.splitlines(keepends=True)[:-1])); say("N4 the cut fell between the record and its line in LEDGER.txt", out, kw); led.write_bytes(b)

def test_n5_good_way_one_power_cut(tmp_path, monkeypatch):
    """The operator pastes what the programs print; nothing else."""
    out, kw, go = raw_run(tmp_path, monkeypatch); f = out.parent / V.LOGS_DIRNAME / V.INTERRUPTIONS
    for p in f.parent.iterdir(): p.unlink()
    lg(out, 1, "start 1: commit abc\n"); why = V.may_resume(out); print("\n@@ N5 the launcher prints:", why, end="")
    begin = re.search(r"The line begins '(.*?: outside \| )'", why[0])[1]; f.write_text(begin + "power cut 14:05, boot id changed\n"); print("\n@@ N5 the operator writes:", f.read_text().strip(), "->", V.may_resume(out) or "may be resumed", end="")
    go(); lg(out, 2, "start 2: commit abc\nstart2 exit 0\n"); r = say("N5 all flown, no re-run yet", out, kw); print("\n@@ N5 open:", r["unresolved_inputs"], end="")
    _rerun(out, key="G4-1/tour_s2"); _rerun(out); say("N5 after the re-runs", out, kw)
    f.write_bytes(b"\xef\xbb\xbf" + f.read_bytes().replace(b"\n", b"\r\n")); say("N5 the same line saved by a Windows editor with a byte order mark", out, kw)
    f.write_bytes(f.read_bytes()[3:]); say("N5 the same with Windows line ends", out, kw); f.write_bytes(f.read_text().encode("utf-16")); say("N5 the same written by PowerShell 5.1 with > (UTF-16)", out, kw)

def test_n6_reruns_mended(tmp_path, monkeypatch):
    out, kw = _decided(tmp_path, monkeypatch); _rerun(out); d = V.selfcheck_dir(out); log = d / V.SELFCHECK_LOG; b = log.read_bytes(); L = b.splitlines(keepends=True); res = next(d.glob("SELFCHECK_0001*")); rb = res.read_bytes()
    print("\n@@ N6 folder:", sorted(x.name for x in d.iterdir()), end="")
    def again(name):
        try: x = _rerun(out); print(f"\n@@ {name}: a new attempt {x['attempt']} identical {x['identical']}", end="")
        except Exception as e: print(f"\n@@ {name}: {type(e).__name__} {str(e)[:60]}...", end="")
        say(name + ", then", out, kw)
    log.write_bytes(b"".join(L[:-1])); say("N6a result written, no line", out, kw); again("N6a")
    log.write_bytes(b"".join(L[:-1]) + L[-1][:30]); again("N6b line torn")
    log.write_bytes(b[:-1]); say("N6c only the line end missing", out, kw); again("N6c")
    s = json.loads(rb); s["identical"] = False; res.write_bytes(json.dumps(s).encode()); log.write_bytes(b"".join(L[:-1])); say("N6d a NOT identical result without its line", out, kw); again("N6d")
    res.write_bytes(json.dumps(s).encode()[:-5]); log.write_bytes(b"".join(L[:-1])); again("N6e a NOT identical result, torn 5 bytes before its end, without its line")
    _cause(out, "rerun 1: outside | power cut"); r = say("N6e with its cause", out, kw); print(" | set aside in the report:", [x["file"] for x in r["set_aside"]], end="")

def test_n7_result_forged_or_foreign(tmp_path, monkeypatch):
    out, kw = _decided(tmp_path, monkeypatch); _rerun(out); d = V.selfcheck_dir(out); log = d / V.SELFCHECK_LOG; b = log.read_bytes(); L = b.splitlines(keepends=True); res = next(d.glob("SELFCHECK_0001*"))
    s = json.loads(res.read_bytes()); s["harness_exception"] = True; s["identical"] = False; res.write_bytes(json.dumps(s).encode()); log.write_bytes(b"".join(L[:-1])); say("N7 result of a re-run with an error of our own, without its line, before mending", out, kw)
    try: _rerun(out)
    except Exception as e: print("\n@@ N7", type(e).__name__, end="")
    say("N7 after mending", out, kw)

def test_n8_second_judge(tmp_path, monkeypatch):
    out, kw = _decided(tmp_path, monkeypatch); _rerun(out)
    base = {"word": "PASS", "exit": 0, "differs": False, "said": "x", "sha256": {}}
    for ch in ({}, {"exit": 1}, {"exit": 3}, {"word": None}, {"word": None, "exit": -11}, {"word": "INCOMPLETE", "exit": 1}, {"word": "INVALID", "exit": 1}, {"word": None, "differs": True}, {"exit": -9}): say(f"N8 second judge {ch}", out, {**kw, "second": lambda *a, ch=ch: {**base, **ch}})
    def dies(*a): raise OSError(12, "Cannot allocate memory")
    say("N8 it cannot be started", out, {**kw, "second": dies}); say("N8 not asked", out, {**kw, "second": None})

def test_n9_missing_logs(tmp_path, monkeypatch):
    out, kw = _decided(tmp_path, monkeypatch); _rerun(out); logs = out.parent / V.LOGS_DIRNAME
    lg(out, 2, "Fatal Python error: Segmentation fault\nstart2 exit 139\n"); (logs / "start2.log").unlink(); say("N9 a start that crashed before its line in STARTS.txt, its log deleted, no HEAD_at_launch.txt", out, kw)
    (logs / "HEAD_at_launch.txt").write_text("start 1\nstart 2\n"); say("N9 with HEAD_at_launch.txt", out, kw)
    (logs / "start2.log").write_text(""); say("N9 an empty log", out, kw); (logs / "start2.log").write_bytes(b"\0" * 400); say("N9 a log of zero bytes", out, kw)

def test_n10_lost(tmp_path, monkeypatch):
    """A tour that is lost twice, and one lost by a start whose log says exit 0."""
    out, kw, go = raw_run(tmp_path, monkeypatch)
    try: go(make_exec(interrupt_seed=2))
    except R.Interrupted: pass
    go(); lg(out, 1, "start 1: commit abc\nstart1 exit 137\n"); lg(out, 2, "start 2: commit abc\nstart2 exit 0\n"); lg(out, 3, "start 3: commit abc\nstart3 exit 0\n"); _cause(out, f"start 1: {OK}"); _rerun(out)
    say("N10 start 2 says exit 0 although tour 2 was still missing after it; tour 2 also lost in start 1, not repeated", out, kw)
    _log(out, 1, STOP % "low memory before tour G4-1/tour_s2: free 1.20 GB"); _cause(out); say("N10 only start 2 lost it, with exit 0", out, kw)
