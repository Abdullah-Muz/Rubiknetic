"""Tests of tools/scored_run_recorder.py on fabricated /proc folders and a fake dmesg (no simulation, no real /proc
values judged). Written 2026-12-23 while PR3's start 3 ran, before any PR3 record was opened; revised the same day
after the review (docs/REVIEW_CRASH_RULES_2026-12-23.md) and after its closure check (N1, N4, N5, finding 11's
partial write). Results: FREEZE_COMMIT_EDITS.md section 2.10."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import types
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("scored_run_recorder", HERE / "scored_run_recorder.py")
R = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R)

# the kernel's pid (4980) differs from the worker's pid inside WSL (2679074), as for PR3 (review finding 9)
KILL = ("[86402.123456] Out of memory: Killed process 4980 (python) total-vm:1153344kB, anon-rss:237008kB, "
        "file-rss:1104kB, shmem-rss:0kB, UID:1000 pgtables:1608kB oom_score_adj:0")
CC = ("[86403.000001] WSL (7045 - CaptureCrash): Capturing crash for pid: 3002866, executable: !usr!bin!python3.12, "
      "signal: 11")
WORKER = 2679074


def fake_proc(root: Path, avail_kb=8_000_000, oom_kill=9, boot="boot-1", others=12, other_jobs=False) -> Path:
    p = root / "proc"
    p.mkdir(parents=True, exist_ok=True)
    (p / "meminfo").write_text(f"MemTotal:       32000000 kB\nMemAvailable:   {avail_kb} kB\n"
                               "SwapTotal:       8388608 kB\nSwapFree:        6000000 kB\n")
    (p / "vmstat").write_text(f"nr_free_pages 1000\noom_kill {oom_kill}\n")
    (p / "uptime").write_text("86500.25 1000.00\n")
    (p / "sys" / "kernel" / "random").mkdir(parents=True, exist_ok=True)
    (p / "sys" / "kernel" / "random" / "boot_id").write_text(boot + "\n")

    def pid(n, cmd, env, name, rss=0, swap=0, adj="0"):
        d = p / str(n)
        d.mkdir(exist_ok=True)
        (d / "cmdline").write_bytes(b"\0".join(x.encode() for x in cmd) + b"\0")
        if env is not None:
            (d / "environ").write_bytes(b"\0".join(x.encode() for x in env) + b"\0")
        (d / "status").write_text(f"Name:\t{name}\nVmSize:\t 1127680 kB\nVmRSS:\t {rss + 1000} kB\n"
                                  f"RssAnon:\t {rss} kB\nVmSwap:\t {swap} kB\n")
        (d / "oom_score_adj").write_text(f"{adj}\n")
    pid(4000, ["python", "-B", "experiments/E9_scored_g4/run.py", "scored"], ["HOME=/h"], "python", 300000)
    pid(WORKER, ["python", "-c", "from multiprocessing.spawn import spawn_main"],
        ["HOME=/h", f"{R.RUNNER_ENV}={root / 'results'}"], "python", 603308, 100)
    if other_jobs:                                   # closure check N5: workers of other jobs carry the marker too
        pid(8001, ["python", "-c", "spawn_main"], [f"{R.RUNNER_ENV}=/elsewhere/results"], "python", 900000)
        pid(8002, ["python", "-c", "spawn_main"], [f"{R.RUNNER_ENV}={root / 'results2'}"], "python", 800000)
        pid(8003, ["python", "-c", "spawn_main"], [f"{R.RUNNER_ENV}={root / 'selfcheck_runs' / 'a1'}"], "python",
            700000)
    for i in range(others):
        pid(7000 + i, ["python", "train.py", "--secret-arg"], ["HOME=/h"], "python", 10000 * (i + 1), 0, "1000")
    pid(6999, ["sshd"], None, "sshd", 500)                       # no environ file: another user's process
    return p


def args(tmp, out=None, stop=None, max_hours=240.0):
    return types.SimpleNamespace(out=str(out or tmp / "ev" / "rec.jsonl"), results=str(tmp / "results"),
                                 stop_when=None if stop is None else str(stop), max_hours=max_hours)


def lines(path) -> list[dict]:
    return [json.loads(x) for x in Path(path).read_text().splitlines()]


def go(tmp, out, dm, n=1, proc=None, **kw):
    return R.record(args(tmp, out, **kw), proc=proc or fake_proc(tmp), dmesg=dm, sleep=lambda s: None,
                    clock=lambda: 0.0, max_loops=n)


class Dm:
    def __init__(self, *batches):
        self.batches, self.i = list(batches), 0

    def __call__(self):
        b = self.batches[min(self.i, len(self.batches) - 1)]
        self.i += 1
        if isinstance(b, BaseException):
            raise b
        return (None, b) if isinstance(b, str) else (b, None)


def chain_ok(raws: list[bytes], prev: str) -> str:
    for r in raws:
        assert json.loads(r)["prev_sha256"] == prev
        prev = hashlib.sha256(r).hexdigest()
    return prev


def test_sample_reads_memory_counter_workers_and_the_largest_others_by_name(tmp_path):
    s = R.sample(fake_proc(tmp_path), tmp_path / "results")
    assert s["mem_total_kb"] == 32_000_000 and s["mem_available_kb"] == 8_000_000 and s["swap_free_kb"] == 6_000_000
    assert s["oom_kill"] == 9 and s["boot_id"] == "boot-1" and s["runner_pids"] == [4000]
    assert s["disk_free_kb"] is not None and s["disk_free_kb"] > 0
    assert s["workers"] == [{"pid": WORKER, "name": "python", "vm_size_kb": 1127680, "rss_anon_kb": 603308,
                             "vm_swap_kb": 100, "own_kb": 603408, "oom_score_adj": 0}]
    o = s["largest_others"]
    assert len(o) == 10 and o[0] == {"pid": 7011, "name": "python", "rss_plus_swap_kb": 121000}
    assert all(set(x) == {"pid", "name", "rss_plus_swap_kb"} for x in o)
    assert "secret" not in json.dumps(s)


@pytest.mark.parametrize("avail,period", [(8_000_000, 30.0), (3 * 1024 * 1024, 30.0), (2_500_000, 5.0)])
def test_period_30_s_and_5_s_below_3_gb(tmp_path, avail, period):
    slept = []
    rc = R.record(args(tmp_path), proc=fake_proc(tmp_path, avail_kb=avail), dmesg=Dm([]), sleep=slept.append,
                  clock=lambda: 0.0, max_loops=3)
    assert rc == 0 and slept == [period, period]


def test_only_new_oom_and_crash_lines_including_capturecrash(tmp_path):
    first = ["[100.000001] usb 1-1: new device serial SECRET", "[86401.000000] python invoked oom-killer: gfp_mask=0",
             KILL]
    second = first + ["[86500.000000] eth0: link up", CC]
    out = tmp_path / "ev" / "rec.jsonl"
    go(tmp_path, out, Dm(first, second, second), n=3)
    k = [x for x in lines(out) if x["kind"] == "kernel"]
    assert [x["line"] for x in k] == [first[1], KILL, CC]
    assert [x.get("in_buffer_at_start", False) for x in k] == [True, True, False]
    assert all(x["boot_id"] == "boot-1" for x in k)
    assert "SECRET" not in out.read_text() and "eth0" not in out.read_text()


def test_chain_holds_and_a_restart_continues_it_with_gap_and_no_repeats(tmp_path):
    out = tmp_path / "ev" / "rec.jsonl"
    go(tmp_path, out, Dm([KILL]))
    go(tmp_path, out, Dm([KILL, "[90000.0] Out of memory: x"]))
    chain_ok(out.read_bytes().splitlines(keepends=True), hashlib.sha256(b"").hexdigest())
    ls = lines(out)
    rs = [x for x in ls if x["kind"] == "restart"]
    assert ls[0]["kind"] == "start" and len(rs) == 1 and rs[0]["lines_found"] == 4 and rs[0]["gap_s"] is not None
    assert [x["line"] for x in ls if x["kind"] == "kernel"] == [KILL, "[90000.0] Out of memory: x"]


def test_after_a_restart_of_wsl_lower_stamps_are_recorded_again(tmp_path):
    out = tmp_path / "ev" / "rec.jsonl"
    go(tmp_path, out, Dm([KILL]))
    low = "[5.000000] Out of memory: Killed process 77 (python) total-vm:1100000kB, anon-rss:500000kB"
    go(tmp_path, out, Dm([low]), proc=fake_proc(tmp_path, boot="boot-2"))
    ls = lines(out)
    assert [x for x in ls if x["kind"] == "boot"][0]["new_boot_id"] == "boot-2"
    assert [x["line"] for x in ls if x["kind"] == "kernel"] == [KILL, low]
    go(tmp_path, out, Dm([low]), proc=fake_proc(tmp_path, boot="boot-2"))          # same boot: not again
    assert [x["line"] for x in lines(out) if x["kind"] == "kernel"] == [KILL, low]


@pytest.mark.parametrize("how", ["edited", "removed", "inserted"])
def test_a_chain_broken_inside_is_refused(tmp_path, how, capsys):
    out = tmp_path / "ev" / "rec.jsonl"
    go(tmp_path, out, Dm([KILL]), n=2)
    raw = out.read_bytes().splitlines(keepends=True)
    if how == "edited":
        raw[1] = raw[1].replace(b"8000000", b"9000000")
        assert raw[1] != out.read_bytes().splitlines(keepends=True)[1]
    elif how == "removed":
        del raw[2]
    else:
        raw.insert(2, raw[2])
    out.write_bytes(b"".join(raw))
    before = out.read_bytes()
    assert go(tmp_path, out, Dm([])) == 2
    assert "REFUSED" in capsys.readouterr().err and out.read_bytes() == before


def test_a_half_written_last_line_starts_a_new_part_that_names_it(tmp_path):
    out = tmp_path / "ev" / "rec.jsonl"
    go(tmp_path, out, Dm([KILL]), n=2)
    good = out.read_bytes()
    out.write_bytes(good + b'{"kind": "sample", "mem_av')                   # power loss in mid-line
    assert go(tmp_path, out, Dm([KILL])) == 0
    p2 = out.with_name(out.name + ".part2")
    first = lines(p2)[0]
    last_good = hashlib.sha256(good.splitlines(keepends=True)[-1]).hexdigest()
    assert first["kind"] == "continue_from" and first["earlier_last_good_sha256"] == last_good
    assert first["earlier_good_lines"] == len(good.splitlines()) and first["prev_sha256"] == last_good
    assert [x["kind"] for x in lines(p2)][1] == "restart"
    assert [x for x in lines(p2) if x["kind"] == "kernel"] == []               # KILL was already recorded
    assert go(tmp_path, out, Dm([])) == 0                                        # continues part 2
    assert not out.with_name(out.name + ".part3").exists()
    chain_ok(p2.read_bytes().splitlines(keepends=True), last_good)
    raw = p2.read_bytes().splitlines(keepends=True)
    p2.write_bytes(raw[0].replace(last_good.encode(), b"0" * 64) + b"".join(raw[1:]))
    assert go(tmp_path, out, Dm([])) == 2                                        # a forged continue_from


def test_a_cut_end_is_a_valid_shorter_chain_shown_by_the_restart_line(tmp_path):
    out = tmp_path / "ev" / "rec.jsonl"
    go(tmp_path, out, Dm([KILL]), n=3)
    raw = out.read_bytes().splitlines(keepends=True)
    out.write_bytes(b"".join(raw[:3]))
    assert go(tmp_path, out, Dm([])) == 0
    assert [x for x in lines(out) if x["kind"] == "restart"][0]["lines_found"] == 3


def test_ends_by_itself_on_the_stop_file_or_after_the_time_limit(tmp_path):
    stop = tmp_path / "ev" / "STOP"
    calls = []

    def dm():
        calls.append(1)
        if len(calls) == 2:
            stop.write_text("after the last re-run\n")
        return [], None
    out = tmp_path / "ev" / "a.jsonl"
    assert R.record(args(tmp_path, out, stop=stop), proc=fake_proc(tmp_path), dmesg=dm, sleep=lambda s: None,
                    clock=lambda: 0.0) == 0
    assert lines(out)[-1] == {**lines(out)[-1], "kind": "end", "reason": "stop file"} and len(calls) == 2
    t = iter([0.0, 10.0, 7201.0, 7202.0])
    out2 = tmp_path / "ev" / "b.jsonl"
    assert R.record(args(tmp_path, out2, max_hours=2.0), proc=fake_proc(tmp_path), dmesg=Dm([]),
                    sleep=lambda s: None, clock=lambda: next(t)) == 0
    assert lines(out2)[-1]["reason"] == "time limit"


@pytest.mark.parametrize("where", ["results", "results/PR3", "E9", "docs"])
def test_refuses_an_out_path_in_the_results_folder_or_the_repository(tmp_path, where, capsys):
    out = {"results": tmp_path / "results" / "rec.jsonl", "results/PR3": tmp_path / "results" / "PR3" / "r.jsonl",
           "E9": R.REPO / "experiments" / "E9_scored_g4" / "scored_logs" / "rec.jsonl",
           "docs": R.REPO / "docs" / "rec.jsonl"}[where]
    assert go(tmp_path, out, Dm([])) == 2
    assert not out.exists() and "REFUSED" in capsys.readouterr().err


def test_dmesg_failure_is_recorded_once_and_the_recorder_goes_on(tmp_path):
    out = tmp_path / "ev" / "rec.jsonl"
    go(tmp_path, out, Dm("dmesg exit 1: denied"), n=3)
    k = [x["kind"] for x in lines(out)]
    assert k.count("error") == 1 and k.count("sample") == 3


def test_a_memory_error_in_a_cycle_is_recorded_and_the_recorder_goes_on(tmp_path):
    out = tmp_path / "ev" / "rec.jsonl"
    go(tmp_path, out, Dm(MemoryError("no memory"), [KILL]), n=3)
    ls = lines(out)
    assert any(x["kind"] == "error" and "MemoryError" in x["what"] for x in ls)
    assert [x["line"] for x in ls if x["kind"] == "kernel"] == [KILL] and ls[-1]["kind"] == "end"


KILL2 = ("[86600.000000] Out of memory: Killed process 4990 (python) total-vm:1100000kB, anon-rss:500000kB, "
         "oom_score_adj:0")


def test_oom_counter_rise_is_judged_after_the_same_cycles_dmesg(tmp_path):
    """Closure check N4: the kill counted in cycle 2 has its line in cycle 2's dmesg: not marked; cycle 3's has none."""
    out = tmp_path / "ev" / "rec.jsonl"
    p = fake_proc(tmp_path, oom_kill=9)
    counters, batches, n = [9, 10, 11, 11], [[KILL], [KILL, KILL2], [KILL, KILL2], [KILL, KILL2]], {"i": 0}

    def dm():                                        # the sample of cycle i was read before this call
        n["i"] += 1
        if n["i"] < len(counters):
            (p / "vmstat").write_text(f"oom_kill {counters[n['i']]}\n")
        return batches[n["i"] - 1], None
    R.record(args(tmp_path, out), proc=p, dmesg=dm, sleep=lambda s: None, clock=lambda: 0.0, max_loops=4)
    ls = lines(out)
    smp = [x for x in ls if x["kind"] == "sample"]
    assert [x["oom_kill_rose_without_line"] for x in smp] == [False, False, True, False]
    assert [x["oom_kills_without_line"] for x in smp] == [0, 0, 1, 1]
    kinds = [x["kind"] for x in ls]
    assert kinds.index("sample") < kinds.index("kernel")          # a cycle writes its sample, then its lines


def test_capturecrash_pid_is_matched_against_this_runs_runner_and_workers(tmp_path):
    """Closure check N1: a CaptureCrash line names the WSL pid; it is marked only if the run listed that pid."""
    ours = CC.replace("3002866", str(WORKER)).replace("[86403.000001]", "[86404.000001]")
    runner = CC.replace("3002866", "4000").replace("[86403.000001]", "[86405.000001]")
    out = tmp_path / "ev" / "rec.jsonl"
    go(tmp_path, out, Dm([], [CC, ours, runner]), n=2)
    k = {x["line"]: x for x in lines(out) if x["kind"] == "kernel"}
    assert (k[CC]["capture_pid"], k[CC]["capture_pid_of_run"]) == (3002866, False)
    assert (k[ours]["capture_pid"], k[ours]["capture_pid_of_run"]) == (WORKER, True)
    assert k[runner]["capture_pid_of_run"] is True
    go(tmp_path, out, Dm([KILL2]), n=1, proc=fake_proc(tmp_path / "empty", others=0))  # a restart keeps the pids
    late = CC.replace("3002866", str(WORKER)).replace("[86403.000001]", "[86900.000001]")
    go(tmp_path, out, Dm([late]), n=1, proc=fake_proc(tmp_path / "empty", others=0))
    assert [x for x in lines(out) if x.get("line") == late][0]["capture_pid_of_run"] is True
    assert "capture_pid" not in [x for x in lines(out) if x.get("line") == KILL2][0]


def test_only_workers_whose_marker_names_this_run_are_listed(tmp_path):
    """Closure check N5: the marker's value must be this run's results folder or a folder under selfcheck_runs."""
    s = R.sample(fake_proc(tmp_path, other_jobs=True), tmp_path / "results")
    assert [w["pid"] for w in s["workers"]] == [8003, WORKER]
    assert {8001, 8002} <= {x["pid"] for x in s["largest_others"]}
    assert R.ours(str(tmp_path / "results" / ".." / "results"), tmp_path / "results")
    assert not R.ours(str(tmp_path / "results2"), tmp_path / "results")


def test_a_failed_write_in_mid_file_is_skipped_and_never_refused(tmp_path, monkeypatch):
    """Review finding 11 (closure check): a full disk cuts one write; the next write starts on a new line, a restart
    skips the piece, counts it and continues the same file."""
    out = tmp_path / "ev" / "rec.jsonl"
    out.parent.mkdir()
    ch = R.Chain(out)
    ch.write({"kind": "start"})
    real_open = open

    class Half:
        def __init__(self, f):
            self.f = f

        def __enter__(self):
            return self

        def __exit__(self, *a):
            self.f.close()

        def write(self, b):
            self.f.write(b[:12])
            raise OSError(28, "No space left on device")
    monkeypatch.setattr(R, "open", lambda p, m: Half(real_open(p, m)), raising=False)
    with pytest.raises(OSError):
        ch.write({"kind": "sample", "mem_available_kb": 1})
    monkeypatch.undo()
    ch.write({"kind": "error", "what": "cycle: OSError"})
    raw = out.read_bytes().splitlines(keepends=True)
    assert len(raw) == 3 and raw[1].startswith(b'{"kind"') and not raw[1].rstrip().endswith(b"}")
    assert go(tmp_path, out, Dm([])) == 0
    assert not out.with_name(out.name + ".part2").exists()
    good = [json.loads(r) for r in out.read_bytes().splitlines(keepends=True) if r != raw[1]]
    chain_ok([r for r in out.read_bytes().splitlines(keepends=True) if r != raw[1]], hashlib.sha256(b"").hexdigest())
    rs = [x for x in good if x["kind"] == "restart"][0]
    assert rs["broken_lines_skipped"] == 1 and rs["lines_found"] == 2
    raw2 = out.read_bytes().splitlines(keepends=True)
    out.write_bytes(b"".join(raw2[:2] + raw2[3:]))              # removing a good line instead: still refused
    assert go(tmp_path, out, Dm([])) == 2


def test_writes_nothing_but_its_file_and_never_signals(tmp_path):
    res = tmp_path / "results"
    res.mkdir()
    (res / "STARTS.txt").write_text("x\n")
    proc = fake_proc(tmp_path)
    before = sorted(str(p) for p in tmp_path.rglob("*"))
    out = tmp_path / "ev" / "rec.jsonl"
    go(tmp_path, out, Dm([KILL]), n=2, proc=proc)
    after = sorted(str(p) for p in tmp_path.rglob("*"))
    assert set(after) - set(before) == {str(out), str(out.parent)}
    src = (HERE / "scored_run_recorder.py").read_text()
    for bad in ("os.kill", "signal.", "killpg", "send_signal", ".terminate(", "shutil", "unlink", "rmtree"):
        assert bad not in src, bad
    assert src.count("subprocess.run(") == 1 and '["dmesg"]' in src


def test_a_vanishing_process_is_skipped(tmp_path):
    p = fake_proc(tmp_path)
    (p / str(WORKER) / "status").unlink()
    assert R.sample(p, tmp_path / "results")["workers"] == []
