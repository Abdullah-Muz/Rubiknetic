"""Reviewer's attacks on Y7 (verdict.py, rule 6). Run in the trial state: see REVIEW_R4.md, section 'Reading of Y7 to Y10'. Each prints what the verdict says."""
import json, sys, shutil
from pathlib import Path
ROOT = Path.cwd(); sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
import pytest
import test_g4_verdict as T
from test_g4_verdict import V, R, _decided, _rerun, _log, _cause, _broken, STATED, ENV, make_exec
OK = "outside | the operator's word"
def say(name, out, kw, **more):
    try: r = V.verdict(out, **kw, **more); print(f"\n@@ {name}: {r['status']}{' final' if r['final'] else ''} | open {len(r['rule6']['open'])} failed {len(r['rule6']['failed'])}" + ("" if r["status"] != "INVALID" else " | " + str(r.get("problems"))[:160]), end="")
    except Exception as e: print(f"\n@@ {name}: raises {type(e).__name__}: {str(e)[:120]}", end=""); return None
    return r
TB = "Traceback (most recent call last):\n  File \"run.py\", line 1, in <module>\n"

def test_signals(tmp_path, monkeypatch):
    out, kw = _decided(tmp_path, monkeypatch); _rerun(out); _cause(out, f"start 1: {OK}")
    for n in (132, 134, 135, 136, 137, 139): _log(out, 1, f"start1 exit {n}"); say(f"A1 start ends with exit {n}, word 'outside'", out, kw)

@pytest.mark.parametrize("err", ["ImportError: a bug of ours", "KeyError: 'x'", "PicklingError: Can't pickle", "TypeError: x"])
def test_interrupted_by_own_error(tmp_path, monkeypatch, err):
    out, kw = _decided(tmp_path, monkeypatch); _rerun(out); _cause(out, f"start 1: {OK}")
    _log(out, 1, f"INTERRUPTED after 5 s: {err}. Resume with the same command.\nstart1 exit 3"); say(f"A2 INTERRUPTED by {err[:22]}, word 'outside'", out, kw)

def test_reset_phase_really_gives_that_line(tmp_path):
    class Bad(make_exec()):
        @staticmethod
        def reset_phase(): raise ImportError("a bug of ours")
    root, raw, doc = None, None, None
    try: T._run(tmp_path, n=2, mode="scored", executor=Bad)
    except Exception as e: print("\n@@ A2 real runner raises", type(e).__name__, e, end="")
    print("\n@@ A2 what the real runner prints:", (tmp_path / "run/scored_logs/start1.log").read_text().splitlines()[1][:110], end="")

def test_segfault_before_the_line(tmp_path, monkeypatch):
    out, kw = _decided(tmp_path, monkeypatch); _rerun(out); p = out.parent / V.LOGS_DIRNAME / "start2.log"
    for t, n in (("Fatal Python error: Segmentation fault\nstart2 exit 139\n", "segfault"), ("start2 exit 134\n", "abort")):
        p.write_text(t); say(f"A3 a later start ends by {n} before its line in STARTS.txt", out, kw)

def test_memwait_then_crash(tmp_path, monkeypatch):
    out, kw = _decided(tmp_path, monkeypatch); _rerun(out); _cause(out)
    _log(out, 1, "INTERRUPTED after 21700 s: low memory before tour G4-1/tour_s2: free 1.2 GB. Resume with the same command.\nstart1 exit 139"); say("A4 waited for memory in vain, then segfault (exit 139), nothing stated", out, kw)

def test_two_logs(tmp_path, monkeypatch):
    out, kw = _decided(tmp_path, monkeypatch); _rerun(out); _cause(out, f"start 1: {OK}")
    _log(out, 1, TB + "ValueError: a bug\nstart1 exit 1"); say("A5 own error, one log", out, kw)
    (out.parent / V.LOGS_DIRNAME / "start9.log").write_text("start 1: commit abc; x\nstart9 exit 3\n"); say("A5 own error, a second log of the same start", out, kw)

@pytest.mark.parametrize("name", ["numpy._core._exceptions._ArrayMemoryError: Unable to allocate 2.00 GiB", "BlockingIOError: [Errno 11] Resource temporarily unavailable", "BrokenPipeError: [Errno 32] Broken pipe", "MemoryError: x", "OSError: [Errno 12] Cannot allocate memory", "TimeoutError: [Errno 110] x"])
def test_outside_called_own(tmp_path, monkeypatch, name):
    out, kw = _decided(tmp_path, monkeypatch); _rerun(out); _cause(out, f"start 1: {OK}")
    _log(out, 1, TB + name + "\nstart1 exit 1"); say(f"B1 ended by {name[:50]}, word 'outside'", out, kw)

def test_load_failed_by_full_disk(tmp_path, monkeypatch):
    class Full(make_exec()):
        started = False
        @classmethod
        def run_tour(cls, trial, s): cls.started = False; raise OSError(28, "No space left on device")
    monkeypatch.setattr(R.time, "sleep", lambda s: None)
    T._run(tmp_path / "r", n=2, mode="scored", executor=Full); line = (tmp_path / "r/run/scored_logs/start1.log").read_text().splitlines()[1]; print("\n@@ B2 the runner prints:", line[:170], end="")
    out, kw = _decided(tmp_path / "v", monkeypatch); _rerun(out); _cause(out, f"start 1: {OK}")
    _log(out, 1, line + "\nstart1 exit 3"); say("B2 no tour could begin because another program filled the disk, word 'outside'", out, kw)

def test_multiline_message(tmp_path, monkeypatch):
    out, kw = _decided(tmp_path, monkeypatch); _rerun(out); _cause(out, f"start 1: {OK}")
    _log(out, 1, TB + "ValueError: the file said:\nOSError: disk\nstart1 exit 1"); say("A6 ValueError whose text has a line 'OSError: disk', word 'outside'", out, kw)
    _log(out, 1, TB + "ValueError: a bug"); say("A7 own error, window closed before the exit line was written, word 'outside'", out, kw)

def test_torn_and_inside(tmp_path, monkeypatch):
    out, kw = _decided(tmp_path, monkeypatch); _rerun(out); _cause(out, "start 1: inside | segfault, recorder line 88"); _log(out, 1, "start1 exit 139"); say("C1 inside", out, kw)
    led = out / "LEDGER.txt"; b = led.read_bytes(); led.write_bytes(b[:-30]); say("C1 inside, and the last ledger line is cut", out, kw); say("C1 the same with --failed-by-rule", out, kw, failed_by_rule=STATED); led.write_bytes(b)
    (V.selfcheck_dir(out) / "SELFCHECK_0002_x.json").write_text("{}"); say("C2 inside, and a file of a re-run without its log line", out, kw, failed_by_rule=STATED)

def test_words(tmp_path, monkeypatch):
    out, kw = _decided(tmp_path, monkeypatch); _rerun(out); _log(out, 1, "start1 exit 137")
    for w in ("start 1: outside", " start 1: inside | x", "start 01: outside | x", "START 1: outside | x", "start 1: outsi", "start 1: inside | x\nstart 1: outside | y", "start 1: outside | x\nstart 2: outside | y"): _cause(out, *w.split("\n")); say(f"D1 {w!r}", out, kw)
    _log(out, 1, "start1 exit 0"); _cause(out, "start 1: inside | said by the operator"); say("D2 the operator says inside, the log says exit 0", out, kw)
    _cause(out); say("D3 all in order, no file line", out, kw); say("D4 run_stopped with all records", out, kw, run_stopped="compute_cap"); say("D5 run_stopped and failed_by_rule", out, kw, run_stopped="compute_cap", failed_by_rule=STATED)
    _log(out, 1, "start1 exit 137"); say("D6 no cause, run_stopped", out, kw, run_stopped="abandoned")

def test_stale_line(tmp_path, monkeypatch):
    """The cause written for a start whose STARTS line was cut (Y9) is taken for the next start of that number."""
    root, raw, out = T._run(tmp_path, n=3, mode="scored", executor=make_exec(interrupt_seed=2))
    doc = R.load_trials(raw, plan_root=root); arts = {"model.xml": R._sha((root / "model.xml").read_bytes()), **doc["plan_hashes"]}
    st = out / "STARTS.txt"; st.write_bytes(st.read_bytes() + b'{"k": 2, "ti')          # start 2: power cut in the middle of its line
    _cause(out, f"start 1: {OK}", "start 2: outside | power cut, boot id changed"); (out.parent / V.LOGS_DIRNAME / "start2.log").write_text("")
    R.execute(out, doc, "abc", ENV, "abc", executor=make_exec(), arts=arts, check_git=False, log=lambda s: None, in_process=True, mem_available=lambda: 64.0, find_workers=lambda o: [])
    tf = tmp_path / "scored_trials.json"; tf.write_text(json.dumps(raw)); T._decide_all(monkeypatch)
    kw = {**T._kw(root, raw, mode="scored", list_rules=T._rules(n_clean=3)), "registered": None, "trials_file": tf}
    _rerun(out); _rerun(out, key="G4-1/tour_s2")
    _log(out, 2, "start2 exit 139", number=3); (out.parent / V.LOGS_DIRNAME / "start3.log").write_text("start 2: commit abc; x\nstart3 exit 139\n")
    say("E1 the real start 2 ends by a segfault; only the older line 'start 2: outside | power cut' is there", out, kw)
    (out.parent / V.LOGS_DIRNAME / "start3.log").write_text("start 2: commit abc; x\nstart3 exit 0\n"); say("E2 the real start 2 ends well, the older line is still there", out, kw)
    print("\n@@ E3 set_aside named in the report:", "set_aside" in V.report(V.verdict(out, **kw)), end="")

def test_memory(tmp_path, monkeypatch):
    out, kw = _decided(tmp_path, monkeypatch); p = next(out.glob("G4-1/tour_s3.json")); print("\n@@ F1 peak_rss_mb in a record:", json.loads(p.read_text()).get("peak_rss_mb"), end="")
    print("\n@@ F1 verdict.py reads peak_rss_mb:", "peak_rss" in Path(V.__file__).read_text(), end="")

def test_rerun_load_failed(tmp_path, monkeypatch):
    monkeypatch.setattr(R.time, "sleep", lambda s: None); out, kw = _decided(tmp_path, monkeypatch)
    try: _rerun(out, executor=_broken("load"))
    except Exception as e: print("\n@@ G1 re-run, three failed attempts:", type(e).__name__, str(e)[:80], end="")
    _rerun(out); _cause(out, f"rerun 1: {OK}"); say("G1 re-run 1 never began by our own ZeroDivisionError, word 'outside'", out, kw)

def test_power_cut_in_the_reruns(tmp_path, monkeypatch):
    out, kw = _decided(tmp_path, monkeypatch); _rerun(out); d = V.selfcheck_dir(out); log = d / "SELFCHECK_RUNS.txt"; b = log.read_bytes(); lines = b.splitlines(keepends=True)
    _cause(out, "rerun 1: outside | power cut")
    log.write_bytes(b"".join(lines[:-1])); say("H1 re-run: result file written, power cut before its log line", out, kw)
    try: _rerun(out); print("\n@@ H1 a new attempt: made", end="")
    except Exception as e: print("\n@@ H1 a new attempt:", type(e).__name__, str(e)[-120:], end="")
    log.write_bytes(b"".join(lines[:-1]) + lines[-1][:20]); say("H2 re-run: power cut in the middle of the log line", out, kw)
    log.write_bytes(b); (d / "attempt_0002").mkdir(exist_ok=True); (d / V.selfcheck_attempt_dir_name(2)).mkdir(exist_ok=True); [x.rmdir() for x in d.glob("attempt_0002") if x.name != V.selfcheck_attempt_dir_name(2)]; _cause(out); say("H3 re-run 2: folder made, power cut before its start line", out, kw)

def test_not_shown(tmp_path, monkeypatch):
    """One unexplained stop, then a second one of a start that never got its line."""
    out, kw = _decided(tmp_path, monkeypatch); _rerun(out); _log(out, 1, "start1 exit 137"); _cause(out, "start 1: not shown | x")
    (out.parent / V.LOGS_DIRNAME / "start2.log").write_text("start2 exit 137\n"); say("I1 one 'not shown', and a later start killed (137) before its line, nothing said", out, kw)
    _cause(out, "start 1: not shown | x", "log 2: not shown | y"); say("I1 the same, operator tries to say it", out, kw)

def test_short_of_memory_while_loading(tmp_path, monkeypatch):
    """The coordinator's point (a): the real runner, three times errno 12 before the first step, against a MemoryError at the same place."""
    monkeypatch.setattr(R.time, "sleep", lambda s: None)
    for i, exc in enumerate((OSError(12, "Cannot allocate memory"), MemoryError("bad_alloc"))):
        class Short(make_exec()):
            @classmethod
            def run_tour(cls, trial, s): cls.started = False; raise exc
        T._run(tmp_path / f"r{i}", n=2, mode="scored", executor=Short); line = (tmp_path / f"r{i}/run/scored_logs/start1.log").read_text().splitlines()[1]
        out, kw = _decided(tmp_path / f"v{i}", monkeypatch); _rerun(out); _cause(out, f"start 1: {OK}"); _log(out, 1, line + "\nstart1 exit 3"); say(f"K{i} {line[:88]}..., word 'outside'", out, kw)
    print("\n@@ K2 verdict.py names the second judge:", any(x in Path(V.__file__).read_text() for x in ("verify_g4", "second judge")), end="")
