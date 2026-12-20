"""Tests of the PR3 kit (pilot_r3/: make_trials.py, run_pilot.sh, compile_plans.sh, prepare.sh; PROPOSAL tooling) with
fakes: synthetic git repositories under tmp_path with stand-in run.py / compile_batch.py / check_plans.py / run_logged.sh,
a ps stand-in and a meminfo stand-in. No MuJoCo, no simulation, no compile; nothing outside tmp_path is written (the
make_trials tests read the committed PR2 plans as fixtures through build(), never main()).

  cd /mnt/c/dev/<worktree> && OMP_NUM_THREADS=1 ~/.venvs/rubiknetic/bin/python -B -m pytest -q -p no:cacheprovider \
      experiments/E9_scored_g4/pilot_r3/test_kit.py
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
_spec = importlib.util.spec_from_file_location("pilot_r3_make_trials_kit", HERE / "make_trials.py")
M3 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M3)
PR2_PLANS = REPO / "experiments/D28_g4_planner/results/compiled/pilot_r2"
GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@example.invalid", "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"}
linux = pytest.mark.skipif(sys.platform != "linux", reason="bash scripts; WSL/Linux")


# ---- make_trials.py -------------------------------------------------------------------------------------------------
@pytest.mark.skipif(not (PR2_PLANS / "seq_528151.json").exists(), reason="PR2 plans not in this checkout")
def test_every_trial_is_c1_with_label_pr3_and_the_list_loads():
    doc = M3.build([28151, 28152, 28153], PR2_PLANS)          # PR2 plans only as fixtures (build(), not main())
    assert [t["hold"] for t in doc["trials"]] == ["c1"] * 3
    assert [t["exp"] for t in doc["trials"]] == ["PR3"] * 3
    assert doc["config"]["min_free_mem_gb"] == 2.0 and doc["config"]["workers"] == 1
    M3.R.load_trials(doc)


@pytest.mark.parametrize("seeds,msg", [
    ("33000", "SEEDS_OK"), ("29899", "already-used"), ("28150", "already-used"), ("28151", "already-used"),
    ("28162", "already-used"), ("28173", "outside the PR3 range"), ("28186", "outside the PR3 range"),
    ("28187-28199", "outside the PR3 range"), ("28163-28173", "outside the PR3 range"),
])
def test_only_28163_28172_are_accepted(tmp_path, seeds, msg):
    with pytest.raises(SystemExit, match=msg):
        M3.main(["--seeds", seeds, "--plans", str(PR2_PLANS), "--out", str(tmp_path / "t.json")])
    assert not (tmp_path / "t.json").exists()


def test_seed_problems_accepts_exactly_the_pr3_block():
    assert M3.seed_problems(list(range(28163, 28173))) == []
    assert M3.seed_problems([28172]) == [] and M3.seed_problems([28173]) != []
    assert M3.PR3_SEEDS == (28163, 28172) and M3.HOLD == "c1" and M3.EXP == "PR3"


def test_outputs_in_old_pilots_and_existing_outputs_are_refused(tmp_path):
    for d in ("pilot_r2", "pilot_d10"):
        with pytest.raises(SystemExit, match="inside pilot_d10/ or pilot_r2/"):
            M3.main(["--seeds", "28163", "--partial", "--plans", str(PR2_PLANS),
                     "--out", str(REPO / f"experiments/E9_scored_g4/{d}/t.json")])
    (tmp_path / "t.json").write_text("{}")
    with pytest.raises(SystemExit, match="exists"):
        M3.main(["--seeds", "28163", "--partial", "--plans", str(PR2_PLANS), "--out", str(tmp_path / "t.json")])


@pytest.mark.parametrize("seeds,n", [("28163", 1), ("28163-28171", 9), ("28164-28172", 9), ("28163,28165-28172", 9)])
def test_a_list_that_is_not_the_whole_block_needs_partial(tmp_path, seeds, n):
    """B01 v2's whole-block rule (round-3 review m2), kept by the kit's builder: the pilot list is 28163-28172."""
    with pytest.raises(SystemExit, match=f"{n} of the 10 PR3 seeds; the pilot list is the whole block"):
        M3.main(["--seeds", seeds, "--plans", str(PR2_PLANS), "--out", str(tmp_path / "t.json")])
    assert not (tmp_path / "t.json").exists()
    assert M3.WHOLE_BLOCK == list(range(28163, 28173))


# ---- B01 v2 compatibility (static reads of the patch file; nothing applied) -----------------------------------------
B01_V2 = REPO / "experiments/D56_g4_round3/patches/B01_c1_only_scoring_v2.patch"
KIT_SUPERSEDES = {"experiments/E9_scored_g4/pilot_r3/make_trials.py", "tests/test_g4_pilot_r3_trials.py"}


def _patch_files(text):
    files, new = [], set()
    cur = None
    for line in text.splitlines():
        if line.startswith("diff --git a/"):
            cur = line.split(" b/", 1)[1]
            files.append(cur)
        elif line.startswith("new file mode") and cur:
            new.add(cur)
    return files, new


@pytest.mark.skipif(not B01_V2.exists(), reason="B01 v2 not in this checkout (merge g4-pr2-rca)")
def test_b01_v2_satisfies_the_launcher_check_and_needs_exactly_the_two_excludes():
    text = B01_V2.read_text(encoding="utf-8")
    files, new = _patch_files(text)
    # the only files v2 creates are the two the kit supersedes; the kit's builder exists, so `git apply` without the
    # excludes refuses ("already exists in working directory")
    assert new == KIT_SUPERSEDES and (HERE / "make_trials.py").exists()
    # v2 sets scored_list.SCORED_HOLDS = ("c1",), the value run_pilot.sh and post_pr3.sh test (no hash is checked)
    sl = text.split("diff --git a/experiments/E9_scored_g4/scored_list.py", 1)[1].split("\ndiff --git ", 1)[0]
    assert any(l.startswith('+SCORED_HOLDS = ("c1",)') for l in sl.splitlines())
    assert 'ast.literal_eval(n.value) == ("c1",)' in (HERE / "run_pilot.sh").read_text()
    # the README's apply command names v2 and both excludes
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    cmd = next(l for l in readme.splitlines() if "git apply" in l and "B01_c1_only_scoring_v2.patch" in l)
    assert all(f"--exclude={p}" in cmd for p in KIT_SUPERSEDES)


# ---- synthetic repository for the shell scripts ---------------------------------------------------------------------
STUB_RUN = """import json, os, sys
from pathlib import Path
a = sys.argv[1:]
open(os.environ["KIT_CALLS"], "a").write(json.dumps(["run.py"] + a) + "\\n")
if "--dry-run" in a:
    print("PR3: 10 trials (holds ['c1'])"); sys.exit(0)
d = Path(a[a.index("--smoke-dir") + 1]) / "results"
d.mkdir(parents=True, exist_ok=True)
(d / "MANIFEST.json").write_text("{}")
if "--stop-after" in a:
    print("deliberate stop"); sys.exit(3)
print("complete: 9 records"); sys.exit(0)
"""
STUB_LOGGED = """RK_INTERRUPTED=0
run_logged() { local log=$1; shift; "$@" 2>&1 | tee -a "$log"; return ${PIPESTATUS[0]}; }
"""
STUB_COMPILE = """import json, os, sys
open(os.environ["KIT_CALLS"], "a").write(json.dumps(["compile_batch.py"] + sys.argv[1:]) + "\\n")
a = sys.argv[1:]
os.makedirs(a[a.index("--keep") + 1]); open(a[a.index("--out") + 1], "w").write("{}")
"""
STUB_CHECK = """import json, os, sys
open(os.environ["KIT_CALLS"], "a").write(json.dumps(["check_plans.py"] + sys.argv[1:]) + "\\n")
a = sys.argv[1:]
open(a[a.index("--out") + 1], "w").write(json.dumps({"ok": True}))
sys.exit(int(os.environ.get("KIT_CHECK_RC", "0")))
"""
B01_ON = 'SCORED_HOLDS = ("c1",)\n'


def _git(repo, *a):
    return subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True, text=True,
                          env={**os.environ, **GIT_ENV}).stdout


def trials(seeds=range(28163, 28173), hold="c1", exp="PR3"):
    return {"mode": "smoke", "config": {}, "skipped_draws": [],
            "trials": [{"exp": exp, "tid": f"s{s}", "seed": s, "hold": hold, "fault": None, "scored": False,
                        "plan": f"experiments/D28_g4_planner/results/compiled/pilot_r3/seq_{s + 500000}.json"}
                       for s in seeds]}


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "repo"
    files = {
        "experiments/E9_scored_g4/run.py": STUB_RUN,
        "experiments/E9_scored_g4/scored_list.py": B01_ON,
        "experiments/E9_scored_g4/pilot_r2/logs/PILOT_DONE": "DONE\n",
        "experiments/E9_scored_g4/pilot_r2/check_plans.py": STUB_CHECK,
        "experiments/D28_g4_planner/compile_batch.py": STUB_COMPILE,
        "tools/run_logged.sh": STUB_LOGGED, "tools/verify_g4.py": "", "tools/g4_criteria_dump.py": "",
        "experiments/D36_pilot_report/round2.py": "",
    }
    for s in range(28163, 28173):
        files[f"experiments/D28_g4_planner/results/compiled/pilot_r3/seq_{s + 500000}.json"] = "{}\n"
    for rel, text in files.items():
        (r / rel).parent.mkdir(parents=True, exist_ok=True)
        (r / rel).write_text(text)
    kit = r / "experiments/E9_scored_g4/pilot_r3"
    kit.mkdir(parents=True)
    for f in ("run_pilot.sh", "make_trials.py", "compile_plans.sh", "prepare.sh"):
        shutil.copy(HERE / f, kit / f)
    (r / "experiments/E9_scored_g4/pilot_r3/trials.json").write_text(json.dumps(trials()))
    _git(tmp_path, "init", "-q", str(r))
    _git(r, "add", "-A")
    _git(r, "commit", "-q", "-m", "base")
    mem = tmp_path / "meminfo"
    mem.write_text("MemTotal: 16000000 kB\nMemAvailable: 9000000 kB\n")
    ps = tmp_path / "ps.sh"
    ps.write_text("#!/bin/bash\necho '  PID  PPID COMMAND'\ncat \"$KIT_PS_EXTRA\" 2> /dev/null\n")
    ps.chmod(0o755)
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PR3_", "R3_"))}
    env.update(GIT_ENV, PR3_TEST="1", PR3_REPO=str(r), PR3_P=sys.executable, PR3_PS=str(ps), PR3_MEMINFO=str(mem),
               KIT_CALLS=str(tmp_path / "calls.jsonl"), KIT_PS_EXTRA=str(tmp_path / "ps_extra.txt"), PR3_FREE_GB="9")
    return {"repo": r, "env": env, "tmp": tmp_path, "mem": mem}


def sh(k, script, *args, **extra):
    return subprocess.run(["bash", str(k["repo"] / "experiments/E9_scored_g4/pilot_r3" / script), *args],
                          env={**k["env"], **extra}, capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)


def calls(k):
    p = k["tmp"] / "calls.jsonl"
    return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []


# ---- run_pilot.sh ---------------------------------------------------------------------------------------------------
@linux
def test_launch_runs_deliberate_stop_then_resume_and_writes_pilot_done(repo):
    r = sh(repo, "run_pilot.sh")
    assert r.returncode == 0, r.stdout + r.stderr
    logs = repo["repo"] / "experiments/E9_scored_g4/pilot_r3/logs"
    assert "start1 exit 3" in (logs / "start1.log").read_text() and "start2 exit 0" in (logs / "start2.log").read_text()
    assert (logs / "PILOT_DONE").exists()
    h = (logs / "HEAD_at_launch.txt").read_text()
    assert "label PR3" in h and "kill_resume 1" in h and _git(repo["repo"], "rev-parse", "HEAD").strip() in h
    c = calls(repo)
    assert [x[0] for x in c] == ["run.py"] * 3 and "--dry-run" in c[0] and "--stop-after" in c[1] and "--stop-after" not in c[2]
    assert "experiments/E9_scored_g4/pilot_r3/trials.json" in c[2]
    r = sh(repo, "run_pilot.sh")
    assert r.returncode == 2 and "this pilot has ended" in r.stderr


@linux
def test_kill_resume_off_runs_one_start(repo):
    r = sh(repo, "run_pilot.sh", R3_KILL_RESUME="0")
    assert r.returncode == 0, r.stderr
    assert [("--stop-after" in x) for x in calls(repo)] == [False, False]
    assert sh(repo, "run_pilot.sh", R3_KILL_RESUME="2").returncode == 2


@linux
@pytest.mark.parametrize("doc,msg", [
    (trials(hold="straddle"), "not the PR3 list"), (trials(exp="PR2"), "not the PR3 list"),
    (trials(seeds=range(28162, 28172)), "not the PR3 list"), (trials(seeds=[]), "not the PR3 list"),
    (trials(seeds=range(28163, 28172)), "not the PR3 list"), (trials(seeds=[28163]), "not the PR3 list"),
])
def test_launch_refuses_a_list_that_is_not_the_pr3_list(repo, doc, msg):
    p = repo["repo"] / "experiments/E9_scored_g4/pilot_r3/trials.json"
    p.write_text(json.dumps(doc))
    for s in range(28162, 28163):
        q = repo["repo"] / f"experiments/D28_g4_planner/results/compiled/pilot_r3/seq_{s + 500000}.json"
        q.write_text("{}\n")
    _git(repo["repo"], "add", "-A")
    _git(repo["repo"], "commit", "-q", "-m", "list")
    r = sh(repo, "run_pilot.sh")
    assert r.returncode == 2 and msg in r.stderr, r.stderr
    assert calls(repo) == []


@linux
def test_launch_refusals_before_anything_runs(repo):
    rp = repo["repo"]
    (rp / "experiments/E9_scored_g4/pilot_r3/trials.json").write_text(json.dumps(trials(seeds=range(28163, 28172))))
    r = sh(repo, "run_pilot.sh")
    assert r.returncode == 2 and "differs from the commit" in r.stderr
    _git(rp, "checkout", "-q", "--", ".")
    (rp / "experiments/E9_scored_g4/scored_list.py").write_text('SCORED_HOLDS = ("c1", "straddle")\n')
    _git(rp, "commit", "-q", "-am", "no B01")
    r = sh(repo, "run_pilot.sh")
    assert r.returncode == 2 and "B01" in r.stderr
    _git(rp, "revert", "--no-edit", "HEAD")
    (repo["tmp"] / "ps_extra.txt").write_text("4242 1 /usr/bin/python3 experiments/D51_pr2_rca/replay_pr2.py --q4\n")
    r = sh(repo, "run_pilot.sh")
    assert r.returncode == 2 and "another MuJoCo job" in r.stderr and "replay_pr2.py" in r.stderr
    (repo["tmp"] / "ps_extra.txt").write_text("4243 1 bash tools/after_pilot_queue.sh --review-order\n")
    assert "another MuJoCo job" in sh(repo, "run_pilot.sh").stderr
    (repo["tmp"] / "ps_extra.txt").unlink()
    _git(rp, "rm", "-q", "tools/verify_g4.py")
    _git(rp, "commit", "-q", "-m", "no verify_g4")
    r = sh(repo, "run_pilot.sh")
    assert r.returncode == 2 and "tools/verify_g4.py is absent" in r.stderr
    _git(rp, "revert", "--no-edit", "HEAD")
    _git(rp, "rm", "-q", "experiments/E9_scored_g4/pilot_r2/logs/PILOT_DONE")
    _git(rp, "commit", "-q", "-m", "no PR2 done")
    r = sh(repo, "run_pilot.sh")
    assert r.returncode == 2 and "PR2 has not ended" in r.stderr
    assert calls(repo) == [] and not (rp / "experiments/E9_scored_g4/pilot_r3/logs/HEAD_at_launch.txt").exists()


@linux
def test_launch_refuses_an_uncommitted_list(repo):
    rp = repo["repo"]
    _git(rp, "rm", "-q", "--cached", "experiments/E9_scored_g4/pilot_r3/trials.json")
    _git(rp, "commit", "-q", "-m", "untrack")
    r = sh(repo, "run_pilot.sh")
    assert r.returncode == 2 and "is not committed" in r.stderr


@linux
def test_low_memory_wait_then_start_or_refuse(repo):
    repo["mem"].write_text("MemAvailable: 1048576 kB\n")                  # 1 GB
    r = sh(repo, "run_pilot.sh", PR3_MEM_POLL_S="1", PR3_MEM_WAIT_MAX_S="2")
    assert r.returncode == 2 and "nothing started" in r.stderr and "waiting 1 s" in r.stdout, r.stdout + r.stderr
    assert [x for x in calls(repo) if "--dry-run" not in x] == []
    assert not (repo["repo"] / "experiments/E9_scored_g4/pilot_r3/logs/HEAD_at_launch.txt").exists()
    # memory frees up while waiting: the launcher starts
    script = f"sleep 1.5; printf 'MemAvailable: 9000000 kB\\n' > {repo['mem']}"
    p = subprocess.Popen(["bash", "-c", script])
    r = sh(repo, "run_pilot.sh", PR3_MEM_POLL_S="1", PR3_MEM_WAIT_MAX_S="30")
    p.wait()
    assert r.returncode == 0 and "launcher: MemAvailable" in r.stdout and "waiting" in r.stdout, r.stdout + r.stderr


@linux
def test_resume_only_after_the_scripted_stop(repo):
    rp = repo["repo"]
    res = rp / "experiments/E9_scored_g4/pilot_r3/run/results"
    res.mkdir(parents=True)
    (res / "MANIFEST.json").write_text("{}")
    r = sh(repo, "run_pilot.sh")
    assert r.returncode == 2 and "already has a MANIFEST" in r.stderr
    logs = rp / "experiments/E9_scored_g4/pilot_r3/logs"
    logs.mkdir(parents=True, exist_ok=True)
    (logs / "start1.log").write_text("start1 exit 3\n")                 # launcher interrupted after the stop
    r = sh(repo, "run_pilot.sh")
    assert r.returncode == 0 and [("--stop-after" in x) for x in calls(repo) if "--dry-run" not in x] == [False]


@linux
def test_test_mode_refuses_the_real_repository(repo):
    r = sh(repo, "run_pilot.sh", PR3_REPO="/mnt/c/dev/Rubiknetic")
    assert r.returncode == 2 and "real repository" in r.stderr


# ---- compile_plans.sh -----------------------------------------------------------------------------------------------
def _no_plans(repo):
    shutil.rmtree(repo["repo"] / "experiments/D28_g4_planner/results/compiled/pilot_r3")
    _git(repo["repo"], "add", "-A")
    _git(repo["repo"], "commit", "-q", "-m", "no plans")


@linux
def test_compile_passes_the_ten_draws_and_the_round2_settings_then_gates(repo):
    _no_plans(repo)
    r = sh(repo, "compile_plans.sh")
    assert r.returncode == 0, r.stdout + r.stderr
    c = calls(repo)
    cb = next(x for x in c if x[0] == "compile_batch.py")
    a = cb[1:]
    assert a[a.index("--seeds") + 1] == ",".join(str(528163 + i) for i in range(10))
    for flag, val in (("--k", "8"), ("--exclude-ranks", "5,6,8"), ("--allowed-tag", "k8-x568-sg10"), ("--workers", "3"),
                      ("--keep", "results/compiled/pilot_r3"), ("--out", "results/compile_pilot_r3_k8x568.json")):
        assert a[a.index(flag) + 1] == val
    ck = next(x for x in c if x[0] == "check_plans.py")[1:]
    assert ck[ck.index("--seeds") + 1] == "28163-28172"
    assert ck[ck.index("--out") + 1] == "experiments/E9_scored_g4/pilot_r3/plan_check.json"
    assert (repo["repo"] / "experiments/E9_scored_g4/pilot_r3/compiler_commit.txt").read_text().strip() == \
        _git(repo["repo"], "rev-parse", "HEAD").strip()
    r = sh(repo, "compile_plans.sh")
    assert r.returncode == 2 and "never overwritten" in r.stderr


@linux
def test_compile_refusals(repo):
    r = sh(repo, "compile_plans.sh")                                     # plan folder exists
    assert r.returncode == 2 and "never overwritten" in r.stderr
    _no_plans(repo)
    assert "GB available" in sh(repo, "compile_plans.sh", PR3_FREE_GB="3").stderr
    (repo["tmp"] / "ps_extra.txt").write_text("77 1 bash experiments/E9_scored_g4/pilot_r3/run_pilot.sh\n")
    assert "another MuJoCo job" in sh(repo, "compile_plans.sh").stderr
    (repo["tmp"] / "ps_extra.txt").unlink()
    (repo["repo"] / "experiments/D28_g4_planner/compile_batch.py").write_text("# changed\n")
    assert "compiler paths" in sh(repo, "compile_plans.sh").stderr
    assert calls(repo) == []


@linux
def test_compile_gate_failure_is_reported(repo):
    _no_plans(repo)
    r = sh(repo, "compile_plans.sh", KIT_CHECK_RC="1")
    assert r.returncode == 1 and "back to the user" in r.stdout


# ---- prepare.sh -----------------------------------------------------------------------------------------------------
@linux
def test_prepare_refusals(repo):
    r = sh(repo, "prepare.sh")
    assert r.returncode == 2 and "trials.json exists" in r.stderr
    _no_plans(repo)
    assert "run compile_plans.sh first" in sh(repo, "prepare.sh").stderr


@linux
def test_prepare_stops_on_a_failing_gate(repo):
    (repo["repo"] / "experiments/E9_scored_g4/pilot_r3/trials.json").unlink()
    r = sh(repo, "prepare.sh", KIT_CHECK_RC="1")
    assert r.returncode == 2 and "fails the static gate" in r.stderr
    assert not (repo["repo"] / "experiments/E9_scored_g4/pilot_r3/trials.json").exists()
