"""Tests of tools/scored_run_recorder.py on fabricated /proc folders and a fake dmesg (no simulation, no real /proc
values judged). Written 2026-12-23 while PR3's start 3 ran, before any PR3 record was opened."""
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

KILL = ("[86402.123456] Out of memory: Killed process 4980 (python) total-vm:1153344kB, anon-rss:237008kB, "
        "file-rss:1104kB, shmem-rss:0kB, UID:1000 pgtables:1608kB oom_score_adj:0")


def fake_proc(root: Path, avail_kb=8_000_000, oom_kill=9, workers=((4980, 603308, 100), ), runner=4000, other=True,
              unreadable_env=True) -> Path:
    p = root / "proc"
    p.mkdir(parents=True, exist_ok=True)
    (p / "meminfo").write_text(f"MemTotal:       32000000 kB\nMemAvailable:   {avail_kb} kB\n"
                               "SwapTotal:       8388608 kB\nSwapFree:        6000000 kB\n")
    (p / "vmstat").write_text(f"nr_free_pages 1000\noom_kill {oom_kill}\n")
    (p / "uptime").write_text("86500.25 1000.00\n")

    def pid(n, cmd, env, name, rss=0, swap=0, adj="0"):
        d = p / str(n)
        d.mkdir(exist_ok=True)
        (d / "cmdline").write_bytes(b"\0".join(x.encode() for x in cmd) + b"\0")
        if env is not None:
            (d / "environ").write_bytes(b"\0".join(x.encode() for x in env) + b"\0")
        (d / "status").write_text(f"Name:\t{name}\nVmSize:\t 1127680 kB\nRssAnon:\t {rss} kB\nVmSwap:\t {swap} kB\n")
        (d / "oom_score_adj").write_text(f"{adj}\n")
    if runner:
        pid(runner, ["python", "-B", "experiments/E9_scored_g4/run.py", "scored"], ["HOME=/h"], "python")
    for w, rss, swap in workers:
        pid(w, ["python", "-c", "from multiprocessing.spawn import spawn_main"],
            ["HOME=/h", f"{R.RUNNER_ENV}=/res"], "python", rss, swap)
    if other:
        pid(7000, ["python", "train.py"], ["HOME=/h"], "python", 999999, 0, "1000")
    if unreadable_env:
        pid(7001, ["sshd"], None, "sshd")                      # no environ file: another user's process
    (p / "self").mkdir(exist_ok=True)
    return p


def args(tmp, out=None, run_done=None, max_hours=168.0):
    return types.SimpleNamespace(out=str(out or tmp / "ev" / "rec.jsonl"), results=str(tmp / "results"),
                                 run_done=None if run_done is None else str(run_done), max_hours=max_hours)


def lines(path) -> list[dict]:
    return [json.loads(x) for x in Path(path).read_text().splitlines()]


class Dm:
    def __init__(self, *batches):
        self.batches, self.i = list(batches), 0

    def __call__(self):
        b = self.batches[min(self.i, len(self.batches) - 1)]
        self.i += 1
        return (None, b) if isinstance(b, str) else (b, None)


def test_sample_reads_memory_counter_and_only_the_runs_workers(tmp_path):
    s = R.sample(fake_proc(tmp_path))
    assert s["mem_available_kb"] == 8_000_000 and s["swap_free_kb"] == 6_000_000 and s["oom_kill"] == 9
    assert s["runner_pids"] == [4000] and s["uptime_s"] == 86500.25
    assert s["workers"] == [{"pid": 4980, "name": "python", "vm_size_kb": 1127680, "rss_anon_kb": 603308,
                             "vm_swap_kb": 100, "own_kb": 603408, "oom_score_adj": 0}]


@pytest.mark.parametrize("avail,period", [(8_000_000, 30.0), (3 * 1024 * 1024, 30.0), (2_500_000, 5.0)])
def test_period_30_s_and_5_s_below_3_gb(tmp_path, avail, period):
    slept = []
    rc = R.record(args(tmp_path), proc=fake_proc(tmp_path, avail_kb=avail), dmesg=Dm([]), sleep=slept.append,
                  clock=lambda: 0.0, max_loops=3)
    assert rc == 0 and slept == [period, period]


def test_only_new_oom_and_crash_lines_are_recorded(tmp_path):
    first = ["[100.000001] usb 1-1: new device serial SECRET", "[86401.000000] python invoked oom-killer: gfp_mask=0",
             KILL]
    second = first + ["[86500.000000] eth0: link up", "[86510.5] python3[4981]: segfault at 0 ip 0 sp 0 error 4"]
    out = tmp_path / "ev" / "rec.jsonl"
    R.record(args(tmp_path, out), proc=fake_proc(tmp_path), dmesg=Dm(first, second, second), sleep=lambda s: None,
             clock=lambda: 0.0, max_loops=3)
    k = [x["line"] for x in lines(out) if x["kind"] == "kernel"]
    assert k == [first[1], KILL, second[-1]]
    assert "SECRET" not in out.read_text() and "eth0" not in out.read_text()


def test_hash_chain_holds_and_a_restart_continues_it_without_repeating_kernel_lines(tmp_path):
    out = tmp_path / "ev" / "rec.jsonl"
    R.record(args(tmp_path, out), proc=fake_proc(tmp_path), dmesg=Dm([KILL]), sleep=lambda s: None,
             clock=lambda: 0.0, max_loops=1)
    R.record(args(tmp_path, out), proc=fake_proc(tmp_path), dmesg=Dm([KILL, "[90000.0] Out of memory: x"]),
             sleep=lambda s: None, clock=lambda: 0.0, max_loops=1)
    raw = out.read_bytes().splitlines(keepends=True)
    prev = hashlib.sha256(b"").hexdigest()
    for r in raw:
        assert json.loads(r)["prev_sha256"] == prev
        prev = hashlib.sha256(r).hexdigest()
    kinds = [x["kind"] for x in lines(out)]
    assert kinds[0] == "start" and "restart" in kinds and kinds[-1] == "end"
    assert [x["line"] for x in lines(out) if x["kind"] == "kernel"] == [KILL, "[90000.0] Out of memory: x"]


@pytest.mark.parametrize("how", ["edited", "removed", "inserted", "no final newline"])
def test_a_broken_chain_is_refused_on_restart(tmp_path, how, capsys):
    out = tmp_path / "ev" / "rec.jsonl"
    R.record(args(tmp_path, out), proc=fake_proc(tmp_path), dmesg=Dm([KILL]), sleep=lambda s: None,
             clock=lambda: 0.0, max_loops=2)
    raw = out.read_bytes().splitlines(keepends=True)
    if how == "edited":
        raw[1] = raw[1].replace(b"8000000", b"9000000")
        assert raw[1] != out.read_bytes().splitlines(keepends=True)[1]
    elif how == "removed":
        del raw[2]
    elif how == "inserted":
        raw.insert(2, raw[2])
    else:
        raw[-1] = raw[-1].rstrip(b"\n")
    out.write_bytes(b"".join(raw))
    before = out.read_bytes()
    rc = R.record(args(tmp_path, out), proc=fake_proc(tmp_path), dmesg=Dm([]), sleep=lambda s: None,
                  clock=lambda: 0.0, max_loops=1)
    assert rc == 2 and "REFUSED" in capsys.readouterr().err and out.read_bytes() == before


def test_ends_by_itself_when_run_done_appears_or_after_the_time_limit(tmp_path):
    done = tmp_path / "scored_logs" / "RUN_DONE"
    calls = []

    def dm():
        calls.append(1)
        if len(calls) == 2:
            done.parent.mkdir(parents=True, exist_ok=True)
            done.write_text("DONE\n")
        return [], None
    out = tmp_path / "ev" / "a.jsonl"
    assert R.record(args(tmp_path, out, run_done=done), proc=fake_proc(tmp_path), dmesg=dm, sleep=lambda s: None,
                    clock=lambda: 0.0) == 0
    assert lines(out)[-1]["kind"] == "end" and lines(out)[-1]["reason"] == "run done" and len(calls) == 2
    t = iter([0.0, 10.0, 7201.0, 7202.0])
    out2 = tmp_path / "ev" / "b.jsonl"
    assert R.record(args(tmp_path, out2, max_hours=2.0), proc=fake_proc(tmp_path), dmesg=Dm([]),
                    sleep=lambda s: None, clock=lambda: next(t)) == 0
    assert lines(out2)[-1]["reason"] == "time limit"


@pytest.mark.parametrize("where", ["results", "results/PR3", "E9"])
def test_refuses_an_out_path_in_the_results_or_runner_folder(tmp_path, where, capsys):
    out = {"results": tmp_path / "results" / "rec.jsonl", "results/PR3": tmp_path / "results" / "PR3" / "r.jsonl",
           "E9": R.REPO / "experiments" / "E9_scored_g4" / "scored_logs" / "rec.jsonl"}[where]
    assert R.record(args(tmp_path, out), proc=fake_proc(tmp_path), dmesg=Dm([]), sleep=lambda s: None,
                    clock=lambda: 0.0, max_loops=1) == 2
    assert not out.exists() and "REFUSED" in capsys.readouterr().err


def test_dmesg_failure_is_recorded_once_and_the_recorder_goes_on(tmp_path):
    out = tmp_path / "ev" / "rec.jsonl"
    R.record(args(tmp_path, out), proc=fake_proc(tmp_path), dmesg=Dm("dmesg exit 1: denied"), sleep=lambda s: None,
             clock=lambda: 0.0, max_loops=3)
    k = [x["kind"] for x in lines(out)]
    assert k.count("error") == 1 and k.count("sample") == 3


def test_writes_nothing_but_its_file_and_never_signals(tmp_path):
    res = tmp_path / "results"
    res.mkdir()
    (res / "STARTS.txt").write_text("x\n")
    proc = fake_proc(tmp_path)
    before = sorted(str(p) for p in tmp_path.rglob("*"))
    out = tmp_path / "ev" / "rec.jsonl"
    R.record(args(tmp_path, out), proc=proc, dmesg=Dm([KILL]), sleep=lambda s: None,
             clock=lambda: 0.0, max_loops=2)
    after = sorted(str(p) for p in tmp_path.rglob("*"))
    assert set(after) - set(before) == {str(out), str(out.parent)}
    src = (HERE / "scored_run_recorder.py").read_text()
    for bad in ("os.kill", "signal.", "killpg", "send_signal", ".terminate(", "shutil", "unlink", "rmtree"):
        assert bad not in src, bad
    assert src.count("subprocess.run(") == 1 and '["dmesg"]' in src


def test_a_vanishing_process_is_skipped(tmp_path):
    p = fake_proc(tmp_path)
    (p / "4980" / "status").unlink()
    assert R.sample(p)["workers"] == []
