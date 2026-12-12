"""Tests of tools/post_pilot_check.py on a synthetic pilot folder inside a throw-away git repository in tmp_path, with a
fake /proc. No MuJoCo, no access to the real pilot folder. Run (WSL, repo root):

  python -B -m pytest -p no:cacheprovider -o addopts="" -q -rsf tools/test_post_pilot_check.py
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("post_pilot_check", HERE / "post_pilot_check.py")
P = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(P)

PILOT_REL = "experiments/E9_scored_g4/pilot_d10"
FROZEN = ["experiments/E9_scored_g4/run.py", "src/rubiknetic/cube_logic"]
TRIALS = [{"exp": "D10", "tid": f"s{s}"} for s in range(28145, 28151)]


def g(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-C", str(repo), *args],
                          check=True, capture_output=True, text=True).stdout.strip()


def jl(objs) -> str:
    return "".join(json.dumps(o) + "\n" for o in objs)


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "repo"
    (r / "experiments/E9_scored_g4").mkdir(parents=True)
    (r / "src/rubiknetic/cube_logic").mkdir(parents=True)
    (r / "experiments/E9_scored_g4/run.py").write_text("# runner\n")
    (r / "src/rubiknetic/cube_logic/a.py").write_text("# logic\n")
    (r / "README").write_text("x\n")
    (r / ".gitignore").write_text("logs/\n")
    g(r, "init", "-q", "-b", "main")
    g(r, "add", "-A")
    g(r, "commit", "-q", "-m", "base")
    return r


def pilot(repo: Path, n_records=0, n_ledger=None, done=False, starts=1, logs=None, frozen=FROZEN) -> Path:
    """A pilot folder as run.py + run_pilot.sh leave it (names and line formats as in run.py / run_pilot.sh)."""
    base = g(repo, "rev-parse", "HEAD")
    p = repo / PILOT_REL
    res = p / "run" / "results"
    (res / "D10").mkdir(parents=True)
    (p / "logs").mkdir()
    (p / "trials.json").write_text(json.dumps({"trials": TRIALS}))
    (res / "MANIFEST.json").write_text(json.dumps({"commit": base + "+smoke", "frozen_paths": frozen,
                                                   "trials": TRIALS, "mode": "smoke"}))
    for t in TRIALS[:n_records]:
        (res / "D10" / f"{t['tid']}.json").write_text(json.dumps({"tid": t["tid"]}))
    n_ledger = n_records if n_ledger is None else n_ledger
    (res / "LEDGER.txt").write_text(jl({"exp": "D10", "tid": t["tid"], "sha256": "0" * 64, "start": 1}
                                       for t in TRIALS[:n_ledger]))
    (res / "STARTS.txt").write_text(jl({"k": k, "time": f"2026-12-12T0{k}:00:00+00:00", "head": base,
                                        "present": [], "orphans": [], "reconciled": []} for k in range(1, starts + 1)))
    for k, text in (logs or {}).items():
        (p / "logs" / f"start{k}.log").write_text(text)
    if done:
        (p / "logs" / "PILOT_DONE").write_text("DONE\n")
    return p


def fake_proc(tmp_path: Path, procs: list[tuple[list[str], list[str]]]) -> Path:
    n = 0
    while (tmp_path / f"proc{n}").exists():
        n += 1
    d = tmp_path / f"proc{n}"
    d.mkdir()
    (d / "self").mkdir()                        # non-numeric entries are skipped
    for i, (argv, env) in enumerate(procs, start=100):
        (d / str(i)).mkdir()
        (d / str(i) / "cmdline").write_bytes(b"\0".join(a.encode() for a in argv) + b"\0")
        (d / str(i) / "environ").write_bytes(b"\0".join(e.encode() for e in env) + b"\0")
    return d


RUNNER = ["/home/u/.venvs/rubiknetic/bin/python", "-u", "experiments/E9_scored_g4/run.py", "smoke", "--trials",
          f"{PILOT_REL}/trials.json", "--smoke-dir", f"{PILOT_REL}/run"]
LAUNCH = ["bash", f"{PILOT_REL}/run_pilot.sh"]


def report(repo: Path, state="COMPLETE", n=6, gate="PASS", verdict="PASS", name="d10_pilot_final.json") -> Path:
    d = repo / "experiments/D36_pilot_report/results"
    d.mkdir(parents=True, exist_ok=True)
    rep = {"meta": {"generated_utc": "2026-12-12T22:00:00+00:00"},
           "status": {"n_trials": 6, "n_records": n, "run_state": {"state": state, "why": "synthetic"},
                      "pilot_closure": {"closed": state == "COMPLETE"}},
           "a_verdict_criteria": {"verdict": {"status": verdict}, "d8_judged_summary": {"gate": gate}},
           "c_resources": {"peak_rss_mb_max": 2100.0, "memory_rule_candidates_gb": {"a": 3.5}},
           "d_stand_contact": {"highlight": {"n_robot_stand_contact": 0}},
           "e_carry_slip": {"summary": {"n_rca_required": 0}}}
    (d / name).write_text(json.dumps(rep))
    return d / name


def run(repo, tmp_path, capsys, procs=(), extra=()):
    proc = fake_proc(tmp_path, list(procs))
    code = P.main([PILOT_REL, "--repo", str(repo), "--proc", str(proc), *extra])
    return code, capsys.readouterr().out


def snapshot(d: Path) -> dict:
    return {q: (q.stat().st_mtime_ns, hashlib.sha256(q.read_bytes()).hexdigest()) for q in d.rglob("*") if q.is_file()}


# ---- tests -----------------------------------------------------------------------------------------------------------
def test_running_pilot_waits_and_finds_runner_launcher_and_worker(repo, tmp_path, capsys):
    p = pilot(repo, n_records=1, starts=2, logs={1: "start 1: commit x+smoke; 6 of 6 trials to run; orphans\n",
                                                 2: "start 2: commit x+smoke; 5 of 6 trials to run; orphans\n"})
    res = (p / "run" / "results").resolve()
    code, out = run(repo, tmp_path, capsys, procs=[
        (RUNNER, ["HOME=/h"]), (LAUNCH, []),
        (["python", "-c", "from multiprocessing.spawn import spawn_main"], [f"{P.RUNNER_ENV}={res}"]),
        (["python", "-u", "experiments/E9_scored_g4/run.py", "smoke", "--smoke-dir", "other/run"], []),  # other run
        (["vim", "run.py"], [])])
    assert code == P.WAIT
    assert "runner [100], launcher [101], workers [102]" in out
    assert "NEXT: step 1: wait" in out
    assert "start 2" in out and "log: running" in out
    assert "log: no 'startN exit' line" in out          # start 1's exit line absent (not a problem by itself)


def test_exit_line_parsed(repo, tmp_path, capsys):
    pilot(repo, n_records=1, starts=1, logs={1: "start 1: commit x+smoke; 6 of 6 trials to run\nstart1 exit 3\n"})
    logs = P.parse_logs(repo / PILOT_REL / "logs")
    assert logs[0]["exit"] == 3 and logs[0]["start_line"]["todo"] == 6


def test_no_process_no_pilot_done_is_a_problem(repo, tmp_path, capsys):
    pilot(repo, n_records=2, starts=2)
    code, out = run(repo, tmp_path, capsys)
    assert code == P.PROBLEM
    assert "no pilot process and no logs/PILOT_DONE" in out


def test_no_proc_folder_means_unknown_and_wait(repo, tmp_path, capsys):
    pilot(repo, n_records=2, starts=2)
    code = P.main([PILOT_REL, "--repo", str(repo), "--proc", str(tmp_path / "absent")])
    out = capsys.readouterr().out
    assert code == P.WAIT and "UNKNOWN (no /proc" in out


def test_pilot_done_but_incomplete_needs_user(repo, tmp_path, capsys):
    pilot(repo, n_records=4, done=True, starts=2)
    code, out = run(repo, tmp_path, capsys)
    assert code == P.PROBLEM
    assert "PILOT_DONE does not mean 6/6" in out and "manual resume" in out


def test_record_without_ledger_line_is_incomplete(repo, tmp_path, capsys):
    pilot(repo, n_records=6, n_ledger=5, done=True, starts=2)
    code, out = run(repo, tmp_path, capsys)
    assert code == P.PROBLEM and "records without ledger line: ['D10/s28150']" in out


def test_complete_without_report_is_ready_for_step_2(repo, tmp_path, capsys):
    pilot(repo, n_records=6, done=True, starts=2)
    code, out = run(repo, tmp_path, capsys)
    assert code == P.OK, out
    assert "NEXT: step 2: run the D36 report" in out


def test_stale_or_incomplete_report_is_a_problem(repo, tmp_path, capsys):
    pilot(repo, n_records=6, done=True, starts=2)
    report(repo, state="INCOMPLETE", n=5)
    code, out = run(repo, tmp_path, capsys)
    assert code == P.PROBLEM and "stale or not COMPLETE" in out


def test_d8_gate_or_verdict_fail_goes_to_user(repo, tmp_path, capsys):
    pilot(repo, n_records=6, done=True, starts=2)
    report(repo, gate="NOT_CHECKABLE", verdict="NOT PASSED")
    code, out = run(repo, tmp_path, capsys)
    assert code == P.PROBLEM
    assert "D8 gate NOT_CHECKABLE" in out and "pilot smoke verdict NOT PASSED" in out


def test_stage_progression_after_closure(repo, tmp_path, capsys):
    pilot(repo, n_records=6, done=True, starts=2)
    report(repo)
    code, out = run(repo, tmp_path, capsys)
    assert code == P.OK and "steps 3-5: pilot CLOSED" in out
    assert "MEM value (c_resources.memory_rule_candidates_gb.a)" in out and "3.5 GB" in out
    # step 5: records committed (logs/ is git-ignored, forced as the runbook says)
    g(repo, "add", "-A")
    g(repo, "add", "-f", f"{PILOT_REL}/logs")
    g(repo, "commit", "-q", "-m", "pilot records")
    g(repo, "branch", "g4-prereview-fixes")
    g(repo, "checkout", "-q", "g4-prereview-fixes")
    (repo / "experiments/E9_scored_g4/run.py").write_text("# runner v2\n")     # frozen path change on the branch
    g(repo, "commit", "-qam", "branch work")
    g(repo, "checkout", "-q", "main")
    code, out = run(repo, tmp_path, capsys)
    assert code == P.OK and "NEXT: step 6: merge" in out
    assert "branch g4-prereview-fixes vs main" in out and "ahead 1, behind 0" in out
    g(repo, "merge", "-q", "--ff-only", "g4-prereview-fixes")
    code, out = run(repo, tmp_path, capsys)
    assert code == P.OK, out                               # frozen diff after closure is expected (N-R3-6 a)
    assert "NEXT: step 7: re-judge" in out and "1 files: ['experiments/E9_scored_g4/run.py']" in out
    vr = repo / PILOT_REL / "run" / "verdict_runs"
    vr.mkdir()
    (vr / "VERDICT_20261213T000000.000000Z.json").write_text("{}")
    code, out = run(repo, tmp_path, capsys)
    assert code == P.OK and "NEXT: step 8 onwards" in out


def test_frozen_change_before_closure_is_a_problem(repo, tmp_path, capsys):
    pilot(repo, n_records=3, starts=2)
    (repo / "experiments/E9_scored_g4/run.py").write_text("# changed\n")
    code, out = run(repo, tmp_path, capsys, procs=[(RUNNER, [])])
    assert code == P.PROBLEM and "uncommitted changes in frozen paths" in out
    g(repo, "commit", "-qam", "frozen change")
    code, out = run(repo, tmp_path, capsys, procs=[(RUNNER, [])])
    assert code == P.PROBLEM and "a resume would be refused" in out


def test_controller_path_change_is_a_problem_even_after_closure(repo, tmp_path, capsys):
    pilot(repo, n_records=6, done=True, starts=2)
    report(repo)
    (repo / "src/rubiknetic/cube_logic/a.py").write_text("# changed\n")
    g(repo, "commit", "-qam", "controller change")
    code, out = run(repo, tmp_path, capsys, extra=["--no-status"])
    assert code == P.PROBLEM and "controller paths changed" in out
    assert any(x.strip().startswith("frozen paths dirty") and x.rstrip().endswith("not read")
               for x in out.splitlines())


def test_out_json_written_and_guarded_and_folder_unchanged(repo, tmp_path, capsys):
    p = pilot(repo, n_records=6, done=True, starts=2, logs={1: "start 1: x\n", 2: "start 2: x\nstart2 exit 0\n"})
    before = snapshot(p)
    out_json = tmp_path / "state.json"
    code, _ = run(repo, tmp_path, capsys, extra=["--out", str(out_json)])
    assert code == P.OK
    st = json.loads(out_json.read_text())
    assert st["exit"] == 0 and st["pilot"]["n_records"] == 6
    assert P.main([PILOT_REL, "--repo", str(repo), "--out", str(out_json)]) == P.PROBLEM        # exists
    assert P.main([PILOT_REL, "--repo", str(repo), "--out", str(p / "x.json")]) == P.PROBLEM   # inside the pilot
    assert not (p / "x.json").exists()
    assert snapshot(p) == before
    assert not list(repo.rglob("__pycache__"))


def test_git_calls_are_read_only(monkeypatch, repo, tmp_path, capsys):
    pilot(repo, n_records=6, done=True, starts=2)
    calls = []
    real = subprocess.run

    def spy(cmd, *a, **k):
        calls.append(cmd)
        return real(cmd, *a, **k)

    monkeypatch.setattr(P.subprocess, "run", spy)
    run(repo, tmp_path, capsys)
    assert calls
    allowed = {"rev-parse", "diff", "status", "rev-list", "ls-files"}
    for c in calls:
        assert c[:2] == ["git", "--no-optional-locks"], c
        assert c[4] in allowed, c
