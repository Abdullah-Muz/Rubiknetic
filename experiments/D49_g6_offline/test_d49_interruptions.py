"""Draft v3.1 §5.4 / §6.3 in the runner, the integrity check, the verdict and the re-scorer. MuJoCo blocked; the FAKE executor
replays committed D10 records; crashes, memory and the machine's /proc are made up. No real kill of a tour was tested."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import hashlib  # noqa: E402
import json  # noqa: E402
import subprocess  # noqa: E402
from concurrent.futures.process import BrokenProcessPool  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

import g6_combined as GC  # noqa: E402
import g6_exec as X  # noqa: E402
import g6_fake_executor as F  # noqa: E402
import g6_integrity as GI  # noqa: E402
import g6_interruptions as IN  # noqa: E402
import g6_pose_rescore as PR  # noqa: E402
import g6_rerun as RR  # noqa: E402
import g6_rescore as RS  # noqa: E402

R4 = X.R4
CODE = {"experiments/D49_g6_offline/g6_exec.py": "0" * 64, "experiments/D49_g6_offline/g6_camera_end.py": "0" * 64}
ENV = {"mujoco": "fake", "numpy": "fake", "scipy": "fake", "python": "fake", "cpu": "fake", "threads": {}}


class Gone(BaseException):
    """The runner itself dies: nothing after it runs."""


@pytest.fixture(scope="module")
def fixture_list(tmp_path_factory):
    d = tmp_path_factory.mktemp("g6int")
    doc, src = F.d10_fixture_trials(d, {t: int(t[1:]) for t in F.D10_TIDS[:3]}, 500000, interruption_rule="v3.1")
    return d, doc, src


class Case:
    def __init__(self, tmp, d, doc, src, monkeypatch):
        self.tmp, self.d, self.doc, self.src = tmp, d, doc, src
        self.out, self.reg, self.t = tmp / "run", tmp / "reg.jsonl", [0.0]
        self.tids = [t["tid"] for t in doc["trials"]]
        self.proc = tmp / "proc"
        (self.proc / "sys/kernel/random").mkdir(parents=True)
        self.machine()
        monkeypatch.setattr(IN, "PROC", self.proc)
        monkeypatch.setattr(X, "RESUME_ENABLED", True)
        self.boom: dict = {}
        self.ran: list = []
        self.signal = self.rule = None                         # how the made-up worker ended; None: ask the real processes
        real_exit, real_init = X.RunRule.worker_exit, X.RunRule.__init__
        monkeypatch.setattr(X.RunRule, "worker_exit", lambda r: real_exit(r) if self.signal is None else (self.signal, None))

        def init(rule, *a, **k):
            real_init(rule, *a, **k)
            self.rule = rule
        monkeypatch.setattr(X.RunRule, "__init__", init)

    def machine(self, boot="boot-a", oom=0, free_gb=10.0):
        """The files of /proc in the format of the real ones."""
        (self.proc / "sys/kernel/random/boot_id").write_text(boot + "\n")
        (self.proc / "vmstat").write_text(f"nr_free_pages 2093137\noom_kill {oom}\n")
        (self.proc / "meminfo").write_text(f"MemTotal:       15179052 kB\nMemAvailable:{int(free_gb * 1024 ** 2):>11} kB\n"
                                           f"SwapTotal:       4194304 kB\nSwapFree:{4116496:>15} kB\n")

    def readings(self, *values, rss_kb=524288):
        """The runner's own watch reads these (available GB, kill counter), one worker of normal size."""
        w, own = self.rule.watch, IN.OWN_PROC
        keep = w.mem, w.pids, w.kill
        (self.proc / "4242").mkdir(exist_ok=True)
        (self.proc / "4242/status").write_text(f"Name:\tpython\nVmSize:\t 2097152 kB\nVmRSS:\t{rss_kb:>8} kB\nVmSwap:\t       0 kB\n")
        IN.OWN_PROC, w.pids, w.kill = self.proc, lambda: [4242], lambda p, s: None
        try:
            for free, oom in values:
                self.machine(oom=oom, free_gb=free)
                w.mem = lambda free=free: free
                w.tick()
        finally:
            IN.OWN_PROC, (w.mem, w.pids, w.kill) = own, keep

    def outside(self, oom=1):
        """An out-of-memory kill from outside, as the runner sees it: memory short, the counter rises, signal 9."""
        def act(j):
            self.readings((5.0, oom - 1), (1.7, oom - 1), (1.4, oom))
            self.signal = 9
            raise BrokenProcessPool("a worker was terminated abruptly")
        return act

    def error(self, e):
        def act(j):
            raise e
        return act

    def job(self, j, ex):
        todo = self.boom.get(j["tid"])
        self.ran.append(j["tid"])
        if todo:
            todo.pop(0)(j)
        return X.run_job(j, ex)

    def run(self, **kw):
        doc, info = X.load_g6_trials(self.doc, base=self.d)
        return X.execute(self.out, doc, info, "c+smoke", ENV, "c", executor=F.FakeExecutor(self.src), code=CODE, log=lambda s: None,
                         in_process=True, check_git=False, mem_available=kw.pop("mem", lambda: 10.0), find_workers=lambda o: [],
                         sleep=lambda s: self.t.__setitem__(0, self.t[0] + s), clock=lambda: self.t[0], job=self.job,
                         attempt_registry=self.reg, **kw)

    def verdict(self, **kw):
        return GC.combined_verdict(self.out, self.doc, self.d, code=CODE, git=lambda *a: "", attempt_registry=self.reg, **kw)

    def rescore(self):
        return RS.rescore(self.out, self.doc, registry=self.reg)

    def evidence(self):
        return sorted(p for p in IN.folder(self.out).glob("*.json"))


@pytest.fixture
def case(tmp_path, fixture_list, monkeypatch):
    return Case(tmp_path, *fixture_list, monkeypatch)


def passed(v):
    return sorted(t for t, x in v["primary"]["trials"].items() if x.get("pass"))


# ---- one restart after a proven outside crash ---------------------------------------------------------------------------
def test_an_outside_crash_is_restarted_once_and_reported(case, tmp_path):
    assert case.run() == 3                                     # reference: no interruption
    ref = case.verdict()
    assert ref["combined_status"] == "REPORTED" and passed(ref) and ref["interruptions"]["attempts"] == []
    case.out, case.reg = tmp_path / "run2", tmp_path / "reg2.jsonl"
    tid = passed(ref)[0]
    case.boom = {tid: [case.outside()]}
    with pytest.raises(X.Interrupted, match="interrupted from outside"):
        case.run()
    (f,) = case.evidence()
    ev = json.loads(f.read_text())
    assert (ev["cause"], ev["decision"], ev["attempt"]) == ("external", "restart", 1) and len(ev["sources"]) == 3
    assert ev["free_log_gb"] == [5.0, 1.7, 1.4] and "no verdict had been run" in ev["records_opened"]
    assert ev["exit_signal"] == 9 and [w["oom_kill"] for w in ev["window"]] == [0, 0, 1] and ev["window"][-1]["own_gb"] == 0.5
    case.run()
    assert case.ran.count(tid) == 3                            # once in the reference run, twice here
    v = case.verdict()
    assert v["combined_status"] == "REPORTED" and passed(v) == passed(ref), v["comparison"]
    (a,) = v["interruptions"]["attempts"]
    assert (a["tid"], a["attempt"], a["cause"], a["decision"]) == (tid, 1, "external", "restart") and a["sources"] and a["begun_at"]
    assert v["interruptions"]["records_from_a_restart"] == [tid] and tid in v["interruptions"]["statement"]
    assert "is an inference" in v["interruptions"]["statement"] and "is an inference" in ev["note"]
    h1 = [x for xs in v["primary"]["h1"].values() for x in xs if x["tid"] == tid]
    assert h1 == [{"tid": tid, "attempts": 2, "earlier_interrupted_attempts": 1}]      # not a first attempt
    assert v["rescore"]["interruptions"] == [[tid, 1, "external", "restart"]]


def test_a_second_outside_crash_fails_the_solve_and_the_others_go_on(case):
    tid = case.tids[0]
    case.boom = {tid: [case.outside(1), case.outside(2)]}
    for want in ("restarted once", "interrupted 2 times"):
        with pytest.raises(X.Interrupted, match=want):
            case.run()
    assert case.run() == 2 and case.ran.count(tid) == 2        # the third start does not begin it again
    v = case.verdict()
    assert v["combined_status"] == "REPORTED" and tid not in passed(v)
    st = next(iter(v["primary"]["aggregate"]["per_stage"].values()))
    assert st["n_started"] == 3 and tid in st["failed_tids"] and v["primary"]["trials"][tid]["status"] == "NO_RECORD"
    assert [x["decision"] for x in v["interruptions"]["attempts"]] == ["restart", "failed"]


@pytest.mark.parametrize("what,signal,cause", [("own error", None, "internal"), ("killed", 9, "unproven"),
                                               ("segmentation fault", 11, "internal")])
def test_an_inside_or_unproven_crash_fails_that_solve_only(case, what, signal, cause):
    tid = case.tids[1]
    case.signal = signal
    case.boom = {tid: [case.error(BrokenProcessPool("gone") if signal else MemoryError("ours"))]}
    with pytest.raises(X.Interrupted, match="failed solve, not started again"):
        case.run()
    assert json.loads(case.evidence()[0].read_text())["cause"] == cause
    assert case.run() == 1 and case.ran.count(tid) == 1        # the other solve goes on, this one is never begun again
    v = case.verdict()
    st = next(iter(v["primary"]["aggregate"]["per_stage"].values()))
    assert v["combined_status"] == "REPORTED", v["comparison"]
    assert st["n_started"] == 3 and tid in st["failed_tids"] and v["primary"]["trials"][case.tids[2]]["stage"]
    assert v["primary"]["trials"][case.tids[2]].get("status") != "NOT_STARTED"
    assert [(x["cause"], x["decision"]) for x in v["interruptions"]["attempts"]] == [(cause, "failed")]


# ---- no evidence: no resume, no verdict ----------------------------------------------------------------------------------
def crash_of_the_runner(case, tid):
    case.boom = {tid: [case.error(Gone())]}
    with pytest.raises(Gone):
        case.run()


def test_without_evidence_the_run_is_neither_resumed_nor_judged(case):
    crash_of_the_runner(case, case.tids[0])
    assert case.evidence() == []
    with pytest.raises(X.Refusal, match="has no evidence file"):
        case.run()
    with pytest.raises(X.Refusal, match="records not opened"):
        case.verdict()
    assert not (IN.folder(case.out) / IN.OPENED_LOG).exists()
    assert case.rescore()["status"] == "INVALID" and case.rescore()["trials"] == {}        # nothing scored (review B6)
    assert PR.main(["--out", str(case.out)]) == 2
    s, p, _m, _r = GI.integrity(case.out, case.doc, case.d, code=CODE, git=lambda *a: "", attempt_registry=case.reg)
    assert s == "INVALID" and any("no evidence file" in x for x in p)
    with pytest.raises(X.Refusal, match="kill -KILL 7"):       # review C5: says what to do
        X.write_evidence(case.out, case.doc, case.reg, find_workers=lambda o: [{"pid": 7}])
    (ev,) = X.write_evidence(case.out, case.doc, case.reg, find_workers=lambda o: [])
    assert ev["cause"] == "unproven" and ev["decision"] == "failed"      # a vanished runner alone proves nothing
    assert X.write_evidence(case.out, case.doc, case.reg, find_workers=lambda o: []) == []         # nothing twice
    assert case.run() == 2 and case.verdict()["combined_status"] == "REPORTED"
    assert PR.main(["--out", str(case.out)]) == 4              # opened now; the made-up tours have no pose log


@pytest.mark.parametrize("oom,boot", [(5, "boot-a"), (0, "boot-b"), (5, "boot-b")])
def test_a_restarted_machine_or_a_late_counter_is_no_proof(case, oom, boot):
    crash_of_the_runner(case, case.tids[0])
    case.machine(boot=boot, oom=oom)
    (ev,) = X.write_evidence(case.out, case.doc, case.reg, find_workers=lambda o: [])
    assert (ev["cause"], ev["decision"]) == ("unproven", "failed")


def test_what_the_runner_logged_before_it_died_still_counts(case, monkeypatch):
    """The outside kill was seen and logged; only the evidence file could not be written."""
    case.boom = {case.tids[0]: [case.outside()]}
    with monkeypatch.context() as m:
        m.setattr(IN, "settle", lambda *a, **k: (_ for _ in ()).throw(OSError("no space left")))
        with pytest.raises(OSError):
            case.run()
    case.machine(boot="boot-b", oom=0)
    (ev,) = X.write_evidence(case.out, case.doc, case.reg, find_workers=lambda o: [])
    assert (ev["cause"], ev["decision"]) == ("external", "restart")
    assert case.run() == 3 and case.verdict()["combined_status"] == "REPORTED"


def test_a_verdict_on_the_unfinished_run_spoils_later_proof(case):
    with pytest.raises(X.Interrupted):
        case.run(stop_after=1)
    assert case.verdict()["combined_status"] == "INCOMPLETE"
    (IN.folder(case.out) / IN.OPENED_LOG).unlink()             # the mark is in the registry (review B3)
    case.boom = {case.tids[1]: [case.outside()]}
    with pytest.raises(X.Interrupted, match="a verdict had opened"):
        case.run()
    n = len(GI.read_registry(case.reg))
    case.run()
    case.verdict()
    m = len(GI.read_registry(case.reg))
    assert case.verdict()["combined_status"] == "REPORTED" and len(GI.read_registry(case.reg)) == m > n    # finished: no mark


# ---- missing or altered attempts -----------------------------------------------------------------------------------------
def rewrite_begun(case, keep):
    """BEGUN.txt with a line removed and its hash chain repaired."""
    p, out = case.out / GI.BEGUN, b""
    for x in [x for i, x in enumerate(GI.begun_lines(case.out)) if keep(i, x)]:
        x["prev_begun_sha256"] = hashlib.sha256(out).hexdigest()
        out += (json.dumps(x, sort_keys=True) + "\n").encode()
    p.write_bytes(out)


def edit(case, **kw):
    f = case.evidence()[0]
    f.write_text(json.dumps({**json.loads(f.read_text()), **kw}, indent=1, sort_keys=True))


@pytest.mark.parametrize("tamper", ["evidence removed", "evidence edited", "sources removed", "attempt removed", "extra file",
                                    "attempt line edited", "evidence and attempt removed", "memory log removed",
                                    "memory line edited", "memory line added", "what the runner saw edited"])
def test_a_missing_or_altered_attempt_never_passes(case, tamper):
    tid = case.tids[0]
    case.boom = {tid: [case.outside()]}
    with pytest.raises(X.Interrupted):
        case.run()
    case.run()
    assert case.verdict()["combined_status"] == "REPORTED"
    first = next(i for i, x in enumerate(GI.begun_lines(case.out)) if x["tid"] == tid)
    if tamper in ("evidence removed", "evidence and attempt removed"):
        case.evidence()[0].unlink()
    if tamper in ("attempt removed", "evidence and attempt removed"):
        rewrite_begun(case, lambda i, x: i != first)
    if tamper == "evidence edited":
        edit(case, free_log_gb=[0.1])
    if tamper == "sources removed":
        edit(case, sources=[])
    if tamper == "extra file":
        (IN.folder(case.out) / "note.json").write_text("{}")
    if tamper == "attempt line edited":
        rewrite_begun(case, lambda i, x: x["machine"].update(oom_kill=-1) or True)
    log = IN.folder(case.out) / IN.MEMORY_LOG
    if tamper == "memory log removed":
        log.unlink()
    if tamper == "memory line edited":
        log.write_text(log.read_text().replace('"free_gb": 1.7', '"free_gb": 0.7'))
    if tamper == "memory line added":
        x = log.read_text().splitlines(keepends=True)
        log.write_text("".join(x[:2] + x[1:]))
    if tamper == "what the runner saw edited":
        case.reg.write_text(case.reg.read_text().replace('"exit_signal": 9', '"exit_signal": 11'))
    v = case.verdict()
    assert v["combined_status"] == "INVALID" and v["primary"]["aggregate"].get("per_stage") is None
    if tamper != "extra file":                                 # the re-scorer finds it on its own too
        assert case.rescore()["status"] == "INVALID"


def test_a_false_cause_with_a_fitting_hash_is_found(case, monkeypatch):
    """Someone writes 'external' into an evidence file whose facts say otherwise, and logs the matching hash."""
    case.signal = 11
    case.boom = {case.tids[0]: [case.error(BrokenProcessPool("gone"))]}
    with monkeypatch.context() as m:
        m.setattr(IN, "cause", lambda *a, **k: ("external", "because I say so"))
        with pytest.raises(X.Interrupted):
            case.run()
        case.run()
    v = case.verdict()
    assert v["combined_status"] == "INVALID"
    assert any("does not follow from its evidence" in p for p in case.rescore()["problems"])


def test_a_begun_solve_cannot_be_declared_never_begun(case):
    """Review C1 allows a begin without a BEGUN line only if the solve left no trace: not after its line was deleted."""
    crash_of_the_runner(case, case.tids[0])
    case.rule.watch.begin("G6fake", case.tids[0], 1)
    case.readings((9.0, 0))
    rewrite_begun(case, lambda i, x: False)
    assert X.write_evidence(case.out, case.doc, case.reg, find_workers=lambda o: []) == []
    with pytest.raises(X.Refusal, match="an attempt is missing"):
        case.run()


def test_interruptions_of_the_rerun_are_reported(case):
    assert case.run() == 3
    kw = dict(executor=F.FakeExecutor(case.src), base=case.d, env=ENV, head="c", k=1, code=CODE, log=lambda s: None, in_process=True,
              check_git=False, mem_available=lambda: 10.0, find_workers=lambda o: [], job=case.job, attempt_registry=case.reg,
              sleep=lambda s: case.t.__setitem__(0, case.t[0] + s), clock=lambda: case.t[0])
    case.out, first = case.tmp / "rr", case.out
    case.boom = {t: [case.outside()] for t in case.tids}
    with pytest.raises(X.Interrupted, match="restarted once"):
        RR.run_rerun(first, case.doc, case.out, **kw)
    RR.run_rerun(first, case.doc, case.out, **kw)
    rr, case.out = case.out, first
    v = case.verdict(rerun_out=rr)
    (a,) = v["rerun_interruptions"]["attempts"]
    assert a["decision"] == "restart" and v["interruptions"]["attempts"] == [] and v["rerun_status"] == "REPRODUCED", v["rerun"]


def test_a_third_attempt_is_invalid():
    begun = [{"exp": "e", "tid": "t", "start": s, "machine": {}} for s in (1, 2, 3)]
    p = IN.problems(Path("nowhere/run"), begun, {("e", "t")}, [], "a", 3)
    assert any("3 attempts, at most 2" in x for x in p)


# ---- resumes are refused by default --------------------------------------------------------------------------------------
def test_every_resume_is_refused_until_the_rule_is_released(case, monkeypatch, fixture_list):
    d, doc, src = fixture_list
    src_text = Path(X.__file__).read_text(encoding="utf-8")
    assert "\nRESUME_ENABLED = False " in src_text and "\nRESUME_WITHOUT_RULE = False " in src_text
    with pytest.raises(X.Interrupted):
        case.run(stop_after=1)                                 # a clean stop between two solves
    monkeypatch.setattr(X, "RESUME_ENABLED", False)
    with pytest.raises(X.Refusal, match="RESUME_ENABLED = False"):
        case.run()
    assert len(R4.read_lines(case.out / R4.STARTS)) == 1       # no start used
    monkeypatch.setattr(X, "RESUME_ENABLED", True)
    assert case.run() == 2                                     # nothing was in flight: no evidence needed
    plain = json.loads(json.dumps(doc))
    del plain["config"]["interruption_rule"]
    case.doc, case.out, case.reg = plain, case.tmp / "plain", case.tmp / "plain.jsonl"
    with pytest.raises(X.Interrupted):
        case.run(stop_after=1)
    with pytest.raises(X.Refusal, match="no interruption rule"):
        case.run()


def test_config_values(case):
    assert X.rule_config_problems({"config": {"interruption_rule": "v9"}}, 1) and X.rule_config_problems(case.doc, 2)
    assert X.rule_config_problems(case.doc, 1) == [] == X.rule_config_problems({"config": {}}, 3)
    miss = X.missing_rule_items({"mode": "scored", "config": {"pose_log": True, "go_result_sha256": "0" * 64}})
    assert len(miss) == 1 and "interruption_rule" in miss[0] and X.missing_rule_items(case.doc) == []


# ---- memory ---------------------------------------------------------------------------------------------------------------
def test_a_solve_waits_for_6_gb_over_ten_minutes(case):
    vals = [10.0, 10.0] + [9.0] * 5 + [5.9] + [6.0] * 21        # two start checks, then the readings of the first solve
    with pytest.raises(X.Interrupted, match="stop-after"):
        case.run(stop_after=1, mem=lambda: vals.pop(0) if vals else 10.0)
    rec = json.loads((case.out / "G6fake" / f"{case.tids[0]}.json").read_text())
    w = rec["mem_wait"]
    assert w["threshold_gb"] == 6.0 and w["stable_s"] == 600 and w["waited_s"] == 780.0     # 6 readings lost, then 20 x 30 s
    got, why = IN.wait_stable(6.0, mem_available=lambda: 5.0, sleep=lambda s: case.t.__setitem__(0, case.t[0] + s),
                              clock=lambda: case.t[0], log=lambda s: None)
    assert got is None and "less than 6.0 GB" in why
    case.boom = {}
    begun = len(GI.begun_lines(case.out))
    with pytest.raises(X.Interrupted, match="was not begun"):
        case.run(mem=lambda n=[0]: n.__setitem__(0, n[0] + 1) or (10.0 if n[0] < 3 else 5.0))
    assert len(GI.begun_lines(case.out)) == begun               # waiting is not an attempt


def watch(tmp_path, readings, sent, t):
    w = IN.MemoryWatch(tmp_path / "run", mem_available=lambda: readings.pop(0), pids=lambda: [11], clock=lambda: t[0],
                       kill=lambda p, s: sent.append(s.name), log=lambda s: None)
    w.begin("e", "t", 1)
    return w


def test_pause_resume_and_stop(tmp_path):
    sent, t = [], [0.0]
    w = watch(tmp_path, [8.0, 1.9, 3.0, 5.9, 6.0, 8.0, None, 0.9], sent, t)
    acts, every = [], []
    for _ in range(8):
        t[0] += 10
        acts.append(w.tick())
        every.append(w.interval())
    assert acts == ["run", "pause", "paused", "paused", "resume", "run", "run", "stop"]
    assert every == [30, 5, 30, 30, 30, 30, 30, 5]             # every 5 s once less than 3 GB is free
    assert sent == ["SIGSTOP", "SIGCONT", "SIGKILL"] and w.stopped and w.total_pause() == 30.0
    log = IN._lines(IN.folder(tmp_path / "run") / IN.MEMORY_LOG)
    assert [x["act"] for x in log] == ["begin"] + acts and log[2]["free_gb"] == 1.9 and log[1]["tid"] == "t"
    assert {"swap_free_gb", "oom_kill", "boot_id", "size_gb", "rss_gb", "swap_gb", "own_gb", "pids", "prev_sha256"} <= set(log[1])
    raw = (IN.folder(tmp_path / "run") / IN.MEMORY_LOG).read_bytes().splitlines(keepends=True)
    assert [x["prev_sha256"] for x in log] == [hashlib.sha256(b"".join(raw[:i])).hexdigest() for i in range(len(raw))]
    assert w.anchor()["n_lines"] == 9 and w.anchor()["file_sha256"] == hashlib.sha256(b"".join(raw)).hexdigest()
    sent.clear()
    w = watch(tmp_path, [1.5, 3.0], sent, t)
    w.tick()
    t[0] += IN.PAUSE_MAX_S
    assert w.tick() == "stop" and sent == ["SIGSTOP", "SIGKILL"] and w.facts()["paused_s"] == IN.PAUSE_MAX_S
    w = watch(tmp_path, [1.5], sent, t)
    w.tick()
    w.release()
    w.release()
    assert sent[-2:] == ["SIGSTOP", "SIGCONT"]


def test_tonights_crash_replayed(tmp_path, monkeypatch):
    """PR3, 23 December: from 1.2 to 0.34 GB available in about two minutes, swap falling. The runner ends its own solve first."""
    monkeypatch.setattr(IN, "PROC", tmp_path / "none")         # unreadable /proc: the reading is still logged
    sent, t, free = [], [0.0], [9.0, 4.0, 2.6, 1.2, 1.1, 1.0, 0.95, 0.34]
    w = watch(tmp_path, free, sent, t)
    acts = []
    while not w.stopped:
        t[0] += w.interval()
        acts.append(w.tick())
    assert acts == ["run", "run", "run", "pause", "paused", "paused", "stop"] and t[0] == 110.0
    f = w.facts()
    assert IN.cause({"boot_id": "a"}, {"boot_id": "a", "oom_kill": 9}, killed=True, exit_signal=9, planned_peak_gb=1.1, **f)[0] == "external"
    assert [x["free_gb"] for x in f["window"]] == [2.6, 1.2, 1.1, 1.0, 0.95] or f["window"][-1]["free_gb"] == 0.95


def test_a_line_cut_by_a_crash_does_not_void_the_log(tmp_path):
    sent, t = [], [0.0]
    w = watch(tmp_path, [8.0], sent, t)
    w.tick()
    p = IN.folder(tmp_path / "run") / IN.MEMORY_LOG
    p.write_bytes(p.read_bytes() + b'{"act": "ru')
    w = watch(tmp_path, [7.0], sent, t)
    w.tick()
    a = {"kind": IN.RUN_MEMORY, "of_attempt": "a", "tid": "t", **w.anchor()}
    assert IN.memory_problems(tmp_path / "run", [a], "a") == [] and len(IN._raw_lines(p)) == 5
    p.write_bytes(p.read_bytes().replace(b'"free_gb": 8.0', b'"free_gb": 0.8'))
    assert any("chain broken" in x for x in IN.memory_problems(tmp_path / "run", [a], "a"))


def test_pauses_are_not_counted_against_the_time_cap(case):
    def pause(j):
        case.readings((1.5, 0))
        case.t[0] += 3600.0
        case.readings((7.0, 0))
    case.boom = {case.tids[0]: [pause]}
    assert case.run() == 3
    mem = [x for x in GI.read_registry(case.reg) if x.get("kind") == IN.RUN_MEMORY]
    assert [x["paused_s"] for x in mem] == [3600.0, 0.0, 0.0]
    assert X.without_pauses([5000.0, 3], case.out, case.doc, case.reg) == [1400.0, 3]
    v = case.verdict()
    assert v["interruptions"]["pauses"] == 1 and v["interruptions"]["paused_s"] == 3600.0


def test_the_signals_halt_and_end_a_real_process(tmp_path):
    p = subprocess.Popen(["sleep", "60"])

    def state():
        return Path(f"/proc/{p.pid}/stat").read_text().split(")")[-1].split()[0]
    try:
        r = [1.5, 7.0, 0.5]
        w = IN.MemoryWatch(tmp_path / "run", mem_available=lambda: r.pop(0), pids=lambda: [p.pid], log=lambda s: None)
        w.begin("e", "t", 1)
        w.tick()
        import time
        time.sleep(0.2)
        assert state() == "T"
        w.tick()
        time.sleep(0.2)
        assert state() == "S"
        w.tick()
        assert p.wait(timeout=5) == -9
    finally:
        p.poll() is None and p.kill()


def test_the_runner_reads_memory_every_30_s_while_a_solve_runs(monkeypatch):
    calls, ticks = [], []

    def wait(futures, return_when, timeout=None):
        calls.append(timeout)
        return (futures if len(calls) == 3 else set()), set()
    monkeypatch.setattr(X, "futures_wait", wait)
    r = X.RunRule.__new__(X.RunRule)
    every = [30, 5, 5]
    r.on, r.workers = True, {}
    r.watch = type("W", (), {"tick": lambda self: ticks.append(1), "interval": lambda self: every[len(ticks)]})()
    assert r.wait_for({"f"}) == {"f"} and calls == [30, 5, 5] and len(ticks) == 2


def test_no_clock_is_read_inside_the_stepping_code():
    """The code reading behind 'a pause does not change the physics': wall-clock calls sit only in outer main / run functions."""
    import ast
    root = Path(X.REPO)
    seen = {}
    for rel in ("experiments/D28_g4_planner/seq_tour.py", "experiments/D26_handoff_pilot/handoff.py", "experiments/D26_handoff_pilot/signals.py",
                "experiments/D18_two_arm_m7/two_arm.py", "experiments/G3_env/residual/residual_arm.py", "experiments/G3_env/residual/g3_magnets.py",
                "experiments/G3_env/diagnostics/squaring/sq_run.py", "experiments/G3_env/diagnostics/squaring/fresh_check_b1c/fresh_run.py",
                "src/rubiknetic/cube_physics/rig.py", "src/rubiknetic/cube_physics/readout.py", "src/rubiknetic/cube_physics/magnets.py",
                "src/rubiknetic/cube_physics/switching.py"):
        for fn in ast.parse((root / rel).read_text(encoding="utf-8")).body:
            for n in ast.walk(fn):
                if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in ("time", "datetime"):
                    seen.setdefault(rel, set()).add(getattr(fn, "name", "<module>"))
    # the whole tour is seq_tour.run (review): it reads no clock at all; run in the other files is their own command-line path
    assert seen.pop("experiments/D28_g4_planner/seq_tour.py") == {"main"}
    assert set().union(*seen.values()) <= {"main", "run"}, seen
    tour = (root / "experiments/D28_g4_planner/seq_tour.py").read_text(encoding="utf-8")
    assert not [m for m in ("HO.run(", "TA.run(", "FR.main(", "SQR.main(", "RA.main(") if m in tour]
