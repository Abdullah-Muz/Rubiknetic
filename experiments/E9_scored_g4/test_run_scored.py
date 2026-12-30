"""Tests of run_scored.sh (G4 launcher) with a fake $P on a synthetic git repository (RUN_SCORED_TEST=1). No MuJoCo,
no simulation, no seed: the synthetic trial list names one fake plan; the fake python stands in for run.py (dry run,
clean exit, or a spawn pool followed by os._exit(3) as run.py's interruption). Linux/WSL only (/proc, bash).

tools/run_logged.sh is sourced by the launcher; it arrives with the g4-launcher-fix merge (merged first,
POST_PR2_MERGE_PLAN.md section 7). Without it these tests skip. No environment variable is read: an earlier
RUN_LOGGED_SH override was removed because tools/freeze_groups.py scan_env reports every environment read in
experiments/**/test_*.py and an unknown one fails tests/test_freeze_groups.py (merge rehearsal 2, 2026-12-19).

  cd /mnt/c/dev/<worktree> && OMP_NUM_THREADS=1 ~/.venvs/rubiknetic/bin/python -B \
      -m pytest -q -rA -p no:cacheprovider experiments/E9_scored_g4/test_run_scored.py
"""
from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
LAUNCHER = HERE / "run_scored.sh"
COMMIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t",
              "GIT_COMMITTER_EMAIL": "t@example.invalid"}


def _lib() -> Path | None:
    p = REPO / "tools" / "run_logged.sh"
    return p if p.is_file() else None


pytestmark = [pytest.mark.skipif(sys.platform != "linux" or not Path("/proc/self/environ").exists(),
                                 reason="needs Linux /proc (WSL)"),
              pytest.mark.skipif(_lib() is None, reason="tools/run_logged.sh absent (g4-launcher-fix not merged)")]

STAND_IN = r'''
import os, sys, time, json
from concurrent.futures import ProcessPoolExecutor
import multiprocessing

def _task(x):
    return x + 1

if __name__ == "__main__":
    mode = sys.argv[1]
    ex = ProcessPoolExecutor(1, mp_context=multiprocessing.get_context("spawn"), max_tasks_per_child=1)
    assert ex.submit(_task, 1).result() == 2
    time.sleep(0.5)
    print("stand-in: pool up", flush=True)
    if mode == "exit3":
        print("INTERRUPTED stand-in", flush=True)
        os._exit(3)                                  # as run.py after an interruption with a live spawn worker
    if mode == "kill9":
        import signal
        os.kill(os.getpid(), signal.SIGKILL)         # as an out-of-memory kill of run.py (live spawn worker left)
    ex.shutdown(wait=True)
    print("complete: 1 records written this start in 1 s", flush=True)
    sys.exit(0)
'''

FAKE_PY = r'''#!/bin/bash
# fake $P: python snippets (-c) go to the real python; run.py calls are logged and stood in for
REAL=%(real)s
case " $* " in
  *" -c "*) exec "$REAL" "$@" ;;
esac
echo "$*" >> "%(calls)s"
if [[ " $* " == *" --dry-run "* ]]; then
  [ "${FAKE_DRY_RC:-0}" = 0 ] && echo "G4-1: 1 trials (holds ['c1'])"
  exit "${FAKE_DRY_RC:-0}"
fi
mkdir -p experiments/E9_scored_g4/results
[ -f experiments/E9_scored_g4/results/MANIFEST.json ] || echo '{}' > experiments/E9_scored_g4/results/MANIFEST.json
echo '{"start": 1}' >> experiments/E9_scored_g4/results/STARTS.txt
exec "$REAL" -u "%(stand_in)s" "${FAKE_MODE:-clean0}"
'''

FAKE_PS = "#!/bin/bash\necho '  PID  PPID COMMAND'\necho '    1     0 /sbin/init'\n[ -n \"$FAKE_OTHER\" ] && echo \"  4242     1 $FAKE_OTHER\"\nexit 0\n"


def _git(repo: Path, *a: str) -> str:
    r = subprocess.run(["git", "-c", "commit.gpgsign=false", "-C", str(repo), *a], capture_output=True, text=True,
                       env={**os.environ, **COMMIT_ENV})
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def _w(root: Path, rel: str, text: str) -> Path:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


RUNPY = '''FROZEN = %s                                       # set True only when frozen
FROZEN_PATHS = [
    "experiments/E9_scored_g4/run.py",
    "experiments/E9_scored_g4/scored_trials.json",
    "src/rubiknetic/cube_logic",
]
'''


def _trials(mem=2.0, disk=0.001) -> str:
    return json.dumps({"mode": "scored", "config": {"min_free_mem_gb": mem, "min_free_disk_gb": disk},
                       "skipped_draws": [], "trials": [{"exp": "G4-1", "plan": "plans/seq_1490000.json"}]})


def _repo(tmp: Path, frozen: bool = True, mem=2.0) -> tuple[Path, str]:
    repo = tmp / "repo"
    _w(repo, "experiments/E9_scored_g4/run.py", RUNPY % ("True" if frozen else "False"))
    _w(repo, "experiments/E9_scored_g4/scored_trials.json", _trials(mem))
    _w(repo, "plans/seq_1490000.json", "{}")
    _w(repo, "src/rubiknetic/cube_logic/state.py", "s = 0\n")
    _w(repo, "experiments/E9_scored_g4/run_scored.sh", LAUNCHER.read_text(encoding="utf-8"))
    _w(repo, "tools/run_logged.sh", _lib().read_text(encoding="utf-8"))
    _w(repo, ".gitignore", "experiments/E9_scored_g4/results/\nexperiments/E9_scored_g4/scored_logs/\n")
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "freeze")
    return repo, _git(repo, "rev-parse", "HEAD")


def _env(tmp: Path, repo: Path, fc: str | None, avail_kb: int = 8 * 1048576, **extra) -> dict:
    calls = tmp / "calls.txt"
    (tmp / "stand_in.py").write_text(STAND_IN)
    fp = tmp / "fakepy"
    fp.write_text(FAKE_PY % {"real": sys.executable, "calls": calls, "stand_in": tmp / "stand_in.py"})
    fp.chmod(0o755)
    ps = tmp / "fakeps"
    ps.write_text(FAKE_PS)
    ps.chmod(0o755)
    mi = tmp / "meminfo"
    mi.write_text(f"MemTotal:       16000000 kB\nMemFree:         1000000 kB\nMemAvailable:   {avail_kb} kB\n")
    env = {k: v for k, v in os.environ.items() if k not in ("RUBIKNETIC_LAUNCH_TAG", "G4_FREEZE_COMMIT",
                                                            "G4_MEM_THRESHOLD_JSON")}
    env.update({"RUN_SCORED_TEST": "1", "RS_REPO": str(repo), "RS_P": str(fp), "RS_MEMINFO": str(mi),
                "RS_PS": str(ps), "TEST_MARK": uuid.uuid4().hex, "OMP_NUM_THREADS": "1"})
    if fc:
        env["G4_FREEZE_COMMIT"] = fc
    env.update({k: str(v) for k, v in extra.items()})
    return env


def _marked(mark: str) -> list[int]:
    out = []
    for p in Path("/proc").iterdir():
        if p.name.isdigit():
            try:
                if f"TEST_MARK={mark}".encode() in (p / "environ").read_bytes().split(b"\0"):
                    out.append(int(p.name))
            except OSError:
                pass
    return out


def _launch(repo: Path, env: dict, *args: str) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(["bash", str(repo / "experiments/E9_scored_g4/run_scored.sh"), *args], cwd=repo, env=env,
                              capture_output=True, text=True, timeout=90, stdin=subprocess.DEVNULL,
                              start_new_session=True)
    finally:
        left = _marked(env["TEST_MARK"])
        for pid in left:
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass
        assert left == [], "a process of the launch survived"


def _calls(tmp: Path) -> list[str]:
    f = tmp / "calls.txt"
    return f.read_text().splitlines() if f.exists() else []


def _starts(tmp: Path) -> list[str]:
    return [c for c in _calls(tmp) if "run.py scored" in c and "--dry-run" not in c]


LOGS = "experiments/E9_scored_g4/scored_logs"


def test_first_start_completes_after_dry_run_and_logs(tmp_path):
    repo, fc = _repo(tmp_path)
    r = _launch(repo, _env(tmp_path, repo, fc))
    assert r.returncode == 0, r.stdout + r.stderr
    calls = _calls(tmp_path)
    assert len(calls) == 2 and "--dry-run" in calls[0] and calls[1].endswith("run.py scored")
    log = (repo / LOGS / "start1.log").read_text().splitlines()
    assert log[-1] == "start1 exit 0" and "stand-in: pool up" in log
    assert (repo / LOGS / "RUN_DONE").exists()
    head = (repo / LOGS / "HEAD_at_launch.txt").read_text()
    for k in (f"head {fc}", f"freeze_commit {fc}", "test_mode 1", "min_free_mem_gb 2.0", "mem_available_gb 8.00",
              "start 1", "resume 0"):
        assert k in head
    r = _launch(repo, _env(tmp_path, repo, fc))                         # never started again after RUN_DONE
    assert r.returncode == 2 and "RUN_DONE exists" in r.stderr and len(_starts(tmp_path)) == 1


def test_interruption_is_never_restarted_resume_only_on_request(tmp_path):
    repo, fc = _repo(tmp_path)
    r = _launch(repo, _env(tmp_path, repo, fc, FAKE_MODE="exit3"))
    assert r.returncode == 3 and len(_starts(tmp_path)) == 1           # one start only, no automatic retry
    log = (repo / LOGS / "start1.log").read_text().splitlines()
    assert log[-1] == "start1 exit 3" and any(x.startswith("launcher: ") for x in log)   # orphans reaped
    assert "the user decides" in r.stdout and "--resume" in r.stdout and not (repo / LOGS / "RUN_DONE").exists()
    r = _launch(repo, _env(tmp_path, repo, fc))                         # no --resume: refused
    assert r.returncode == 2 and "has a MANIFEST" in r.stderr and len(_starts(tmp_path)) == 1
    r = _launch(repo, _env(tmp_path, repo, fc), "--resume")             # the user's resume
    assert r.returncode == 0, r.stderr
    assert (repo / LOGS / "start2.log").read_text().splitlines()[-1] == "start2 exit 0"
    assert "resume 1" in (repo / LOGS / "HEAD_at_launch.txt").read_text() and len(_starts(tmp_path)) == 2


def test_killed_start_is_named_as_a_signal_and_resumable_on_request(tmp_path):
    """Scored-run rehearsal 2026-12-19 (SR-3): a start killed by a signal (run.py SIGKILLed, e.g. an out-of-memory
    kill) ends with exit 128 + N; the launcher names the signal instead of only the exit-3 text, never restarts, and
    the user's --resume is accepted."""
    repo, fc = _repo(tmp_path)
    r = _launch(repo, _env(tmp_path, repo, fc, FAKE_MODE="kill9"))
    assert r.returncode == 137 and len(_starts(tmp_path)) == 1
    log = (repo / LOGS / "start1.log").read_text().splitlines()
    assert log[-1] == "start1 exit 137" and any(x.startswith("launcher: ") for x in log)  # the orphan worker reaped
    assert "killed by signal 9 (SIGKILL" in r.stdout and "the user decides" in r.stdout
    assert not (repo / LOGS / "RUN_DONE").exists()
    r = _launch(repo, _env(tmp_path, repo, fc), "--resume")
    assert r.returncode == 0, r.stderr
    assert (repo / LOGS / "start2.log").read_text().splitlines()[-1] == "start2 exit 0"


def test_resume_refusals(tmp_path):
    repo, fc = _repo(tmp_path)
    r = _launch(repo, _env(tmp_path, repo, fc), "--resume")
    assert r.returncode == 2 and "no MANIFEST" in r.stderr
    res = repo / "experiments/E9_scored_g4/results"
    res.mkdir(parents=True)
    (res / "MANIFEST.json").write_text("{}")
    (res / "STARTS.txt").write_text("{}\n" * 6)
    r = _launch(repo, _env(tmp_path, repo, fc), "--resume")
    assert r.returncode == 2 and "MAX_STARTS = 6 reached" in r.stderr
    (res / "STARTS.txt").write_text("{}\n")
    _w(repo, f"{LOGS}/start1.log", "complete: 30 records\nstart1 exit 0\n")
    r = _launch(repo, _env(tmp_path, repo, fc), "--resume")
    assert r.returncode == 2 and "nothing to resume" in r.stderr
    assert _starts(tmp_path) == []
    r = _launch(repo, _env(tmp_path, repo, fc), "--force")
    assert r.returncode == 2 and "usage" in r.stderr


def _commit_change(repo: Path, rel: str, text: str) -> None:
    _w(repo, rel, text)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", f"change {rel}")


@pytest.mark.parametrize("case,match", [
    ("not_frozen", "FROZEN is not True"),
    ("no_freeze_commit", "G4_FREEZE_COMMIT is not set"),
    ("bad_freeze_commit", "is not a commit"),
    ("frozen_changed_after_freeze", "frozen paths differ between the freeze commit"),
    ("frozen_dirty", "under frozen paths"),
    ("frozen_untracked", "under frozen paths"),
    ("plan_dirty", "a plan or a launcher file differs"),
    ("plan_uncommitted", "is not committed"),
    ("tracked_change", "tracked changes"),
    ("other_job", "another MuJoCo job"),
    ("other_launcher", "another MuJoCo job"),
    ("low_memory", "memory available < min_free_mem_gb 2.0"),
    ("mem_below_floor", "P-200 (2)"),
    ("mem_not_half_gb", "P-200 (2)"),
    ("mem_threshold_mismatch", "pr2_mem_threshold.py"),
    ("dry_run_refused", "--dry-run refused"),
    ("no_run_logged", "tools/run_logged.sh is absent"),
])
def test_refusals_before_any_start(tmp_path, case, match):
    repo, fc = _repo(tmp_path, frozen=case != "not_frozen", mem={"mem_below_floor": 1.5,
                                                                   "mem_not_half_gb": 2.2}.get(case, 2.0))
    extra: dict = {}
    if case == "no_freeze_commit":
        fc = None
    elif case == "bad_freeze_commit":
        fc = "0" * 40
    elif case == "frozen_changed_after_freeze":
        _commit_change(repo, "src/rubiknetic/cube_logic/state.py", "s = 1\n")
    elif case == "frozen_dirty":
        _w(repo, "experiments/E9_scored_g4/run.py", RUNPY % "True" + "# edited\n")
    elif case == "frozen_untracked":
        _w(repo, "src/rubiknetic/cube_logic/new.py", "x = 1\n")
    elif case == "plan_dirty":
        _w(repo, "plans/seq_1490000.json", '{"changed": 1}')
    elif case == "plan_uncommitted":
        doc = json.loads(_trials())
        doc["trials"].append({"exp": "G4-1", "plan": "plans/seq_1490001.json"})
        _commit_change(repo, "experiments/E9_scored_g4/scored_trials.json", json.dumps(doc))
        _w(repo, "plans/seq_1490001.json", "{}")
        fc = _git(repo, "rev-parse", "HEAD")
    elif case == "tracked_change":
        _w(repo, ".gitignore", "changed\n")
    elif case == "other_job":
        extra["FAKE_OTHER"] = "python -u experiments/D28_g4_planner/seq_tour.py --seed 1"
    elif case == "other_launcher":
        extra["FAKE_OTHER"] = "bash experiments/E9_scored_g4/run_scored.sh"
    elif case == "mem_threshold_mismatch":
        (tmp_path / "thr.json").write_text(json.dumps({"min_free_mem_gb": 2.5}))
        extra["G4_MEM_THRESHOLD_JSON"] = tmp_path / "thr.json"
    elif case == "dry_run_refused":
        extra["FAKE_DRY_RC"] = 2
    elif case == "no_run_logged":
        _git(repo, "rm", "-q", "tools/run_logged.sh")
        _git(repo, "commit", "-q", "-m", "rm")
        fc = _git(repo, "rev-parse", "HEAD")
    env = _env(tmp_path, repo, fc, avail_kb=1048576 if case == "low_memory" else 8 * 1048576, **extra)
    r = _launch(repo, env)
    assert r.returncode == 2, (case, r.stdout, r.stderr)
    assert "REFUSED" in r.stderr and match in r.stderr, (case, r.stderr)
    assert _starts(tmp_path) == []                                      # no run.py start
    assert not (repo / LOGS / "start1.log").exists()


def test_mem_threshold_match_is_accepted(tmp_path):
    repo, fc = _repo(tmp_path, mem=2.5)
    (tmp_path / "thr.json").write_text(json.dumps({"min_free_mem_gb": 2.5}))
    r = _launch(repo, _env(tmp_path, repo, fc, G4_MEM_THRESHOLD_JSON=tmp_path / "thr.json"))
    assert r.returncode == 0, r.stderr
    assert "min_free_mem_gb 2.5" in (repo / LOGS / "HEAD_at_launch.txt").read_text()


def test_test_mode_refuses_the_real_repository(tmp_path):
    env = _env(tmp_path, Path("/mnt/c/dev/Rubiknetic"), "0" * 40)
    r = subprocess.run(["bash", str(LAUNCHER)], env=env, capture_output=True, text=True, timeout=30,
                       stdin=subprocess.DEVNULL)
    assert r.returncode == 2 and "test mode on the real repository" in r.stderr and _calls(tmp_path) == []


def test_production_mode_requires_a_terminal():
    text = LAUNCHER.read_text(encoding="utf-8")
    assert '[ "$TEST" = 1 ] || [ -t 0 ] || die' in text
    assert "REPO=$REAL_REPO" in text and "P=/home/fwdev/.venvs/rubiknetic/bin/python" in text


def test_launcher_shape_as_the_launcher_fix_tests_require():
    text = LAUNCHER.read_text(encoding="utf-8")
    assert subprocess.run(["bash", "-n", str(LAUNCHER)], capture_output=True).returncode == 0
    assert ". tools/run_logged.sh" in text
    code = [x for x in text.splitlines() if not x.lstrip().startswith("#")]
    assert not [x for x in code if re.search(r"\$P\b.*\|\s*tee", x)] and not [x for x in code if "PIPESTATUS" in x]
    assert any(re.fullmatch(r"exit( \S+)?; \}", x.strip()) for x in code)
    pre = [x for x in text[:text.index("# ---- one start")].splitlines() if not x.lstrip().startswith("#")]
    assert not [x for x in pre if re.search(r"\brun_logged\s+\"", x)]   # no start before the start section
    assert text.count('run_logged "$L/start$k.log"') == 1                # exactly one start per invocation
    assert "--stop-after" not in text                                    # scored: no deliberate kill (run.py:1309)
