"""D55 launcher tests with fake workers (bash test double, no MuJoCo, no Python workers). Linux (WSL) only.
Run: OMP_NUM_THREADS=1 python -B -m pytest -p no:cacheprovider -q experiments/D55_scaling_bench/tests"""
from __future__ import annotations

import json
import os
import signal
import sys
import time
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import analyse as AN  # noqa: E402
import bench as B  # noqa: E402

FAKE = HERE / "fake_worker.sh"
PROV = {"git_head": "abc123", "sha256": {B.EXECUTOR: "e" * 64, B.DESIGN["plan"]: "p" * 64}}
SIM = 96.6


def design(**kw):
    d = json.loads(json.dumps(B.DESIGN))
    d.update({"levels": [1, 2], "reps": 1, "sample_s": 0.1, "settle_s": 0.0, "gate_wait_s": 0.0, "gate_poll_s": 1.0})
    d.update(kw)
    return d


class Recorder:
    def __init__(self):
        self.lines = []

    def __call__(self, s):
        self.lines.append(s)


def fake_argv(burn_ms=300, mode="ok", code=0, calls=None, modes=None):
    def argv(wdir: Path, tag: str):
        if calls is not None:
            calls.append(tag)
        m = (modes or {}).get(tag.split("_w")[0].replace("d55_", ""), mode)
        return ["bash", str(FAKE), str(wdir), str(B.DESIGN["seed"]), tag, str(burn_ms), str(SIM), str(code), m]
    return argv


def deps(argv=None, mem=lambda: 12.0, blockers=lambda: [], **kw):
    log = kw.pop("log", Recorder())
    return B.Deps(worker_argv=argv or fake_argv(), mem_available_gb=mem, find_blockers=blockers, log=log,
                  worker_cwd=HERE, poll_s=0.02, kill_wait_s=2.0, **kw)


def alive(pid: int) -> bool:
    try:
        st = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[-1].split()[0]
    except OSError:
        return False
    return st != "Z"


# ---- /proc readers ----------------------------------------------------------------------------------------------------
def _fake_proc(root: Path, pid: int, cmd: list[str], env: dict | None = None, state: str = "S"):
    d = root / str(pid)
    d.mkdir(parents=True)
    (d / "cmdline").write_bytes(b"\0".join(c.encode() for c in cmd) + b"\0")
    (d / "stat").write_text(f"{pid} (python) {state} 1 1 1 0 -1 0 0 0 0 0 10 5 0 0 20 0 1 0 1 1 1\n")
    (d / "environ").write_bytes(b"\0".join(f"{k}={v}".encode() for k, v in (env or {}).items()) + b"\0")


def test_find_blockers_fake_proc(tmp_path):
    _fake_proc(tmp_path, 101, ["python", "-B", "/x/experiments/D28_g4_planner/seq_tour.py", "--seed", "29899"])
    _fake_proc(tmp_path, 102, ["python", "-B", "experiments/E9_scored_g4/run.py", "start"])
    _fake_proc(tmp_path, 103, ["python", "-c", "from multiprocessing.spawn import spawn_main"],
               env={"E9_SCORED_G4_RESULTS": "/r/pilot"})
    _fake_proc(tmp_path, 104, ["python", "other.py", "run.py"])                     # run.py without E9: not a blocker
    _fake_proc(tmp_path, 105, ["python", "seq_tour.py"], state="Z")                 # zombie: ignored
    _fake_proc(tmp_path, 106, ["python", "seq_tour.py"])                            # self: ignored
    (tmp_path / "meminfo").write_text("MemTotal: 15000000 kB\nMemAvailable: 8388608 kB\n")
    found = {b["pid"]: b["why"] for b in B.find_blockers(tmp_path, self_pid=106)}
    assert set(found) == {101, 102, 103}
    assert "E9_SCORED_G4_RESULTS in environment" in found[103]
    assert B.mem_available_gb(tmp_path) == pytest.approx(8.0)
    assert B.mem_available_gb(tmp_path / "nope") is None


def test_cpu_load_and_own_sample(tmp_path):
    (tmp_path / "stat").write_text("cpu  100 0 50 800 20 0 30 0 0 0\ncpu0 1 2 3\n")
    (tmp_path / "loadavg").write_text("4.10 3.20 2.00 5/412 999\n")
    assert B.read_cpu_jiffies(tmp_path) == (180, 1000)
    assert B.read_loadavg(tmp_path) == {"load1": 4.1, "load5": 3.2, "running": 5, "tasks": 412}
    s = B.read_proc_sample(os.getpid())
    assert s["vmrss_mb"] > 1 and s["vmhwm_mb"] >= s["vmrss_mb"] and s["cpu_ticks"] >= 0
    assert B.read_proc_sample(2 ** 22 + 12345) is None


# ---- design -----------------------------------------------------------------------------------------------------------
def test_design_rules():
    assert B.check_design(B.DESIGN) == []
    assert B.DESIGN["seed"] == 29899 and B.DESIGN["stop_after"] == 2 and B.DESIGN["levels"] == [1, 2, 3, 4]
    for s in (28151, 28162, 28145, 12345):
        assert B.check_design({**B.DESIGN, "seed": s})
    assert B.check_design({**B.DESIGN, "plan": "experiments/D28_g4_planner/results/compiled/pilot_r2/x.json"})
    assert B.check_design({**B.DESIGN, "levels": [1, 5]})
    assert B.check_design({**B.DESIGN, "levels": [2, 4]})
    assert B.check_design({**B.DESIGN, "levels": [1, 2, 3, 4, 6]}) == []


def test_g4_block_28151_28199_is_forbidden():
    """G4 round-3 proposal rev 2 on P-208: G6 uses none of 28151-28199 (PR2, round 3 28163-28172, G4 reserve
    28173-28199). seq_tour.SEEDS_OK (DEV_SEED_RANGES) admits them, so only FORBIDDEN_SEEDS refuses them."""
    assert B.G4_RESERVED_SEEDS == set(range(28151, 28200)) <= B.FORBIDDEN_SEEDS
    for s in (28151, 28162, 28163, 28172, 28173, 28199):
        assert any(lo <= s <= hi for lo, hi in B.DEV_SEED_RANGES)
        probs = B.check_design({**B.DESIGN, "seed": s})
        assert any("forbidden" in p for p in probs), (s, probs)
    for s in (28100, 28144, 29899):                              # spent dev seeds outside the block stay allowed
        assert B.check_design({**B.DESIGN, "seed": s}) == [], s


def test_order_estimate_timeout():
    assert B.entry_order([4, 1, 2, 3], 2) == [(1, 1), (1, 2), (1, 3), (1, 4), (2, 4), (2, 3), (2, 2), (2, 1)]
    est = B.estimate(B.entry_order([1, 2, 3, 4], 2), B.DESIGN)
    assert est["optimistic"] < est["middle"] < est["pessimistic"]
    one = B.PLAN_WINDOW_SIM_S / B.PLAN_RTF1
    assert B.worker_wall_s(1, B.PLAN_RTF1, B.PLAN_WINDOW_SIM_S, B.SCENARIOS["middle"]) == pytest.approx(one)
    assert B.worker_wall_s(4, B.PLAN_RTF1, B.PLAN_WINDOW_SIM_S, B.SCENARIOS["middle"]) == pytest.approx(one * 4 / 2.4)
    assert 3.0 < est["optimistic"] < est["pessimistic"] < 7.0
    assert B.speedup({1: 1.0, 4: 2.0}, 2) == pytest.approx(4 / 3)
    assert B.worker_timeout_s(4, B.DESIGN) == pytest.approx(3 * one * 4 / 1.4)


def test_default_argv_and_env(tmp_path):
    a = B.default_worker_argv(B.DESIGN, python="/py")(tmp_path / "w0", "t")
    assert a[:3] == ["/py", "-B", str(B.REPO / B.EXECUTOR)]
    assert a[a.index("--seed") + 1] == "29899" and a[a.index("--stop-after") + 1] == "2"
    assert a[a.index("--plan") + 1] == str(B.REPO / B.DESIGN["plan"]) and a[a.index("--hold") + 1] == "c1"
    os.environ["E9_SCORED_G4_RESULTS"] = "/x"
    try:
        env = B.worker_env(tmp_path)
    finally:
        del os.environ["E9_SCORED_G4_RESULTS"]
    assert "E9_SCORED_G4_RESULTS" not in env and env["OMP_NUM_THREADS"] == "1" and env[B.BENCH_ENV] == str(tmp_path)


def test_git_dir_translation(tmp_path):
    (tmp_path / ".git").write_text("gitdir: C:/Dev/Rubiknetic/.git/worktrees/Rubiknetic_wt_g6_scaling\n")
    assert B._git_dir_args(tmp_path) == ["--git-dir=/mnt/c/Dev/Rubiknetic/.git/worktrees/Rubiknetic_wt_g6_scaling",
                                         f"--work-tree={tmp_path}"]
    d2 = tmp_path / "plain"
    (d2 / ".git").mkdir(parents=True)
    assert B._git_dir_args(d2) == ["-C", str(d2)]


# ---- refusals ---------------------------------------------------------------------------------------------------------
def test_refuses_when_runner_or_tour_alive(tmp_path):
    out = tmp_path / "run"
    blk = [{"pid": 7, "cmdline": "python seq_tour.py", "why": ["seq_tour in command line"]}]
    with pytest.raises(B.Stop) as e:
        B.run_bench(out, design(), deps(blockers=lambda: blk), PROV)
    assert e.value.code == B.EXIT_BLOCKED and not out.exists()


def test_refuses_low_memory_at_start(tmp_path):
    out = tmp_path / "run"
    for m in (7.9, None):
        with pytest.raises(B.Stop) as e:
            B.run_bench(out, design(), deps(mem=lambda: m), PROV)
        assert e.value.code == B.EXIT_LOWMEM and not out.exists()


def test_dry_run_writes_nothing(tmp_path):
    out, log = tmp_path / "run", Recorder()
    blk = [{"pid": 7, "cmdline": "python seq_tour.py", "why": ["seq_tour in command line"]}]
    assert B.run_bench(out, design(levels=[1, 2, 3, 4], reps=2), deps(blockers=lambda: blk, log=log), PROV,
                       dry_run=True) == 0
    assert not out.exists()
    text = "\n".join(log.lines)
    assert "ESTIMATE whole design" in text and "DRY RUN" in text and "pid 7" in text


def test_refuses_blocker_appearing_before_later_entry_and_resumes(tmp_path):
    out = tmp_path / "run"
    calls = {"n": 0}

    def blockers():
        calls["n"] += 1
        # calls: 1 status line, 2 start check, 3 before r1_c1, 4 before r1_c2
        return [{"pid": 9, "cmdline": "seq_tour", "why": ["x"]}] if calls["n"] == 4 else []
    with pytest.raises(B.Stop) as e:
        B.run_bench(out, design(), deps(blockers=blockers), PROV)
    assert e.value.code == B.EXIT_BLOCKED
    assert B.read_result(out / "runs" / "r1_c1")["status"] == "completed"
    assert not (out / "runs" / "r1_c2").exists()
    assert B.run_bench(out, design(), deps(), PROV) == 0
    assert B.read_result(out / "runs" / "r1_c2")["status"] == "completed"


def test_lock_refuses_second_bench(tmp_path):
    out = tmp_path / "run"
    out.mkdir()
    fh = B._lock(out)
    try:
        with pytest.raises(B.Stop) as e:
            B._lock(out)
        assert e.value.code == B.EXIT_LOCKED
    finally:
        fh.close()


# ---- full run, sampling, records --------------------------------------------------------------------------------------
def test_full_fake_run_sampling_and_analysis(tmp_path):
    out = tmp_path / "run"
    d = design(levels=[1, 2, 3], reps=2)
    assert B.run_bench(out, d, deps(fake_argv(burn_ms=400)), PROV) == 0
    order = B.entry_order([1, 2, 3], 2)
    for rep, c in order:
        r = B.read_result(out / "runs" / B.entry_name(rep, c))
        assert r["status"] == "completed", r["notes"]
        assert len(r["workers"]) == c
        for w in r["workers"]:
            assert w["exit_code"] == 0 and w["sim_time_s"] == SIM and w["rec_wall_s"] > 0.3
            assert w["ru_maxrss_mb"] > 0 and w["cpu_s"] > 0.2 and w["wall_process_s"] >= w["rec_wall_s"] - 0.05
            assert w["trace_npz_bytes"] == 100 and not list((out / w["dir"]).glob("*.npz"))   # deleted, size kept
        s = r["summary"]
        assert s["n_records"] == c and s["aggregate_rtf"] == pytest.approx(sum(s["rtf_per_worker"]))
        assert s["worker_cpu_cores_mean"] > 0.5 and "foreign_busy_cores_mean" in s
        lines = [json.loads(x) for x in (out / "runs" / B.entry_name(rep, c) / "samples.jsonl").read_text().splitlines()]
        assert lines and lines[0]["mem_available_gb"] == 12.0
        assert any(len(x["workers"]) == c and all("vmrss_mb" in w and "cpu_ticks" in w for w in x["workers"])
                   for x in lines)
        assert all(x["cpu_jiffies"] and x["load"] for x in lines)
    summ = json.loads((out / "summary.json").read_text())
    assert [e["status"] for e in summ["entries"]] == ["completed"] * 6
    man = json.loads((out / "manifest.json").read_text())
    assert man["key"]["git_head"] == "abc123" and len(man["sessions"]) == 1
    res = AN.analyse(AN.load_entries(out))
    assert res["verdict"] == "analysed" and res["n_valid"] == 6 and set(res["levels"]) == {"1", "2", "3"}
    assert res["sim_time_s_common"] == SIM
    # a second start finds every entry final and runs nothing
    calls = []
    assert B.run_bench(out, d, deps(fake_argv(calls=calls)), PROV) == 0 and calls == []


def test_keep_arrays(tmp_path):
    out = tmp_path / "run"
    B.run_bench(out, design(levels=[1]), deps(fake_argv(burn_ms=50)), PROV, keep_arrays=True)
    assert list((out / "runs" / "r1_c1" / "w0").glob("trace_*.npz"))


# ---- worker errors, timeout, abort ------------------------------------------------------------------------------------
@pytest.mark.parametrize("mode,code,key", [("harness_error", 0, "harness_error"), ("norecord", 0, "record_error"),
                                           ("ok", 3, "exit_code")])
def test_worker_errors(tmp_path, mode, code, key):
    out = tmp_path / "run"
    B.run_bench(out, design(levels=[1]), deps(fake_argv(burn_ms=50, mode=mode, code=code)), PROV)
    r = B.read_result(out / "runs" / "r1_c1")
    assert r["status"] == "worker_error" and r["workers"][0].get(key)
    assert AN.analyse(AN.load_entries(out))["verdict"].startswith("insufficient")


def test_timeout_stops_workers(tmp_path):
    out = tmp_path / "run"
    t = time.monotonic()
    B.run_bench(out, design(levels=[1, 2]), deps(fake_argv(mode="hang"), timeout_s=lambda c: 0.5), PROV)
    assert time.monotonic() - t < 15
    for name in ("r1_c1", "r1_c2"):
        r = B.read_result(out / "runs" / name)
        assert r["status"] == "worker_error" and "timeout" in r["notes"][0]
        assert all(not alive(w["pid"]) for w in r["workers"])


def test_low_memory_abort_stops_level_and_skips_higher(tmp_path):
    out = tmp_path / "run"
    state = {"cur": None}
    log = Recorder()

    def logf(s):
        log(s)
        if s.startswith("START "):
            state["cur"] = s.split()[1].rstrip(":")
        if s.startswith("END "):
            state["cur"] = None

    def mem():
        return 2.5 if state["cur"] == "r1_c2" else 12.0
    argv = fake_argv(burn_ms=200, modes={"r1_c2": "hang"})
    t = time.monotonic()
    assert B.run_bench(out, design(levels=[1, 2], reps=2), deps(argv, mem=mem, log=logf), PROV) == 0
    assert time.monotonic() - t < 20
    st = {n: B.read_result(out / "runs" / n) for n in ("r1_c1", "r1_c2", "r2_c2", "r2_c1")}
    assert st["r1_c2"]["status"] == "aborted_low_mem" and all(not alive(w["pid"]) for w in st["r1_c2"]["workers"])
    assert st["r2_c2"]["status"] == "skipped_after_abort"
    assert st["r1_c1"]["status"] == st["r2_c1"]["status"] == "completed"
    assert any(x.startswith("ABORT r1_c2") for x in log.lines)


def test_memory_gate_waits_then_skips_and_retry(tmp_path):
    out = tmp_path / "run"
    clock = {"t": 0.0}
    sleeps = []

    def sleep(s):
        sleeps.append(s)
        clock["t"] += s
    d = design(levels=[1, 2], gate_wait_s=1800.0, gate_poll_s=120.0)
    phase = {"after_c1": False}

    def logf(s):
        if s.startswith("END r1_c1"):
            phase["after_c1"] = True
    dp = deps(fake_argv(burn_ms=50), mem=lambda: 4.0 if phase["after_c1"] else 8.5, sleep=sleep,
              clock=lambda: clock["t"], log=logf)
    # need for c = 2: 3.0 + 2 x 0.8 = 4.6 GB; start check 8.5 passes, the c = 1 gate (3.8) passes; then 4.0 GB
    assert B.run_bench(out, d, dp, PROV) == 0
    assert B.read_result(out / "runs" / "r1_c1")["status"] == "completed"
    r2 = B.read_result(out / "runs" / "r1_c2")
    assert r2["status"] == "skipped_low_mem" and sleeps.count(120.0) == 15
    # resume without --retry-skipped: nothing to do; with it: the skipped entry runs when memory allows
    calls = []
    B.run_bench(out, d, deps(fake_argv(burn_ms=50, calls=calls)), PROV)
    assert calls == []
    B.run_bench(out, d, deps(fake_argv(burn_ms=50, calls=calls)), PROV, retry_skipped=True)
    assert B.read_result(out / "runs" / "r1_c2")["status"] == "completed" and len(calls) == 2
    assert (out / "runs" / "r1_c2.interrupted.1" / "result.json").exists()


def test_time_cap_skips_remaining(tmp_path):
    out = tmp_path / "run"
    B.run_bench(out, design(levels=[1, 2], reps=2, max_hours=1e-6), deps(fake_argv(burn_ms=50)), PROV)
    sts = [B.read_result(out / "runs" / n)["status"] for n in ("r1_c1", "r1_c2", "r2_c2", "r2_c1")]
    assert sts == ["completed", "skipped_time_cap", "skipped_time_cap", "skipped_time_cap"]


# ---- interrupt and resume ---------------------------------------------------------------------------------------------
def test_interrupt_and_resume(tmp_path):
    out = tmp_path / "run"
    d = design(levels=[1, 2, 3])
    base = fake_argv(burn_ms=100)

    def argv(wdir, tag):
        if "r1_c3" in tag:
            raise KeyboardInterrupt("simulated Ctrl-C at r1_c3")
        return base(wdir, tag)
    with pytest.raises(KeyboardInterrupt):
        B.run_bench(out, d, deps(argv), PROV)
    r1 = B.read_result(out / "runs" / "r1_c1")
    assert r1["status"] == "completed" and B.read_result(out / "runs" / "r1_c2")["status"] == "completed"
    assert (out / "runs" / "r1_c3").exists() and B.read_result(out / "runs" / "r1_c3") is None
    calls = []
    assert B.run_bench(out, d, deps(fake_argv(burn_ms=100, calls=calls)), PROV) == 0
    assert all("r1_c3" in c for c in calls) and len(calls) == 3                 # only the interrupted entry re-ran
    assert B.read_result(out / "runs" / "r1_c1")["ended"] == r1["ended"]
    assert B.read_result(out / "runs" / "r1_c3")["status"] == "completed"
    assert (out / "runs" / "r1_c3.interrupted.1").is_dir()
    assert len(json.loads((out / "manifest.json").read_text())["sessions"]) == 2
    assert AN.analyse(AN.load_entries(out))["n_valid"] == 3                    # interrupted attempt not read


def test_interrupt_with_live_workers_stops_them(tmp_path):
    out = tmp_path / "run"
    n = {"k": 0}

    def load():
        n["k"] += 1
        if n["k"] == 4:
            raise KeyboardInterrupt("simulated SIGTERM")
        return {"load1": 1.0}
    with pytest.raises(KeyboardInterrupt):
        B.run_bench(out, design(levels=[2, 1]), deps(fake_argv(mode="hang"), read_load=load), PROV)
    edir = out / "runs" / "r1_c1"
    assert B.read_result(edir) is None
    time.sleep(0.2)
    me = os.getpid()
    for p in Path("/proc").iterdir():                                           # no hung fake worker left behind
        if p.name.isdigit():
            try:
                cmd = (p / "cmdline").read_bytes()
                ppid = int((p / "stat").read_text().rsplit(")", 1)[-1].split()[1])
            except (OSError, ValueError):
                continue
            assert not (b"fake_worker.sh" in cmd and str(out).encode() in cmd and alive(int(p.name))), (p.name, ppid, me)


def test_resume_refuses_changed_design_or_commit(tmp_path):
    out = tmp_path / "run"
    B.run_bench(out, design(levels=[1]), deps(fake_argv(burn_ms=50)), PROV)
    with pytest.raises(B.Stop) as e:
        B.run_bench(out, design(levels=[1, 2]), deps(), PROV)
    assert e.value.code == B.EXIT_MISMATCH
    with pytest.raises(B.Stop) as e:
        B.run_bench(out, design(levels=[1], reps=2), deps(), {**PROV, "git_head": "other"})
    assert e.value.code == B.EXIT_MISMATCH and "git_head" in str(e.value)


def test_sigterm_handler_raises():
    with pytest.raises(KeyboardInterrupt):
        B._on_term(signal.SIGTERM, None)
