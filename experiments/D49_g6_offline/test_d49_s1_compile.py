"""D49 S1 compile launcher (s1_compile.sh): every refusal and the fake-compile happy path, in a FAKE environment (a
temporary git checkout holding copies of the S0 specs and a decision log, a /proc stand-in and
a fake compile command). No MuJoCo, no compile: the real path of the launcher has never run."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import d49_readonly as RO

HERE = RO.REPO / "experiments" / "D49_g6_offline"
LAUNCHER = HERE / "s1_compile.sh"
SPEC_REL = Path("experiments/D49_g6_offline/s0_dryrun/specs")
APPROVED = "| P-901 | **G6: S1 compile of the 10 S0 stage-S plans approved (UNSCORED)** (test row) | **APPROVED (USER DECISION 2027-01-01)** |"
UNRELATED = "| P-902 | **G4: something else** | ... |"
SIGNED = ("| P-903 | **G4 signed off; freeze commit SHA.** G4 SIGNED OFF: PASS in simulation (c1 one-layer receives only, narrowed after PR2), with the limitations of "
          "the G4 report | **APPROVED (USER DECISION 2027-01-01)** |")

pytestmark = pytest.mark.skipif(not sys.platform.startswith("linux"), reason="the launcher needs bash and /proc (WSL)")

# The fake compile command takes its settings (argument log, exit code, dry-run failure) from fake_compile.json beside
# it, written by the test, and records the environment the launcher handed over from a copy of its whole environment.
# No test module reads a named environment variable (tools/freeze_groups.py scan_env fails on unknown reads; R2-2).
FAKE_COMPILE = r'''
import json, os, sys
from pathlib import Path
a = sys.argv[1:]
cfg = json.loads(Path(__file__).with_name("fake_compile.json").read_text())
handed = dict(os.environ)
with open(cfg["arglog"], "a") as fh:
    fh.write(json.dumps({"argv": a, "cwd": os.getcwd(), "pythonpath": handed.get("PYTHONPATH"),
                         "omp": handed.get("OMP_NUM_THREADS")}) + "\n")
if "--dry-run" in a:
    if cfg.get("dry_fail"):
        print("[dry-run] PROBLEM seed 938003: not plannable")
        sys.exit(1)
    print("[dry-run] would compile 10 plans, 480 ops (fake)")
    sys.exit(0)
assert "--confirm-compile" in a
out = Path(a[a.index("--out") + 1])
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps({"compiled_ok": 10}))
print("COMPILED_OK 10 / 10 (fake)", flush=True)
sys.exit(int(cfg.get("rc", 0)))
'''


def _git(root, *args):
    subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", *args], check=True,
                   capture_output=True, text=True)


def _log(root, *rows):
    """The committed decision log: the S1 approval, an unrelated G4 row and ``rows``."""
    (root / "docs" / "DECISION_LOG.md").write_text("\n".join(["# log", "", "| ID | Decision |", "|---|---|", APPROVED, UNRELATED, *rows]) + "\n")
    _git(root, "commit", "-q", "-am", "log")


@pytest.fixture
def env(tmp_path):
    """A clean fake checkout + every other condition met; returns (env dict, paths)."""
    root = tmp_path / "repo"
    (root / SPEC_REL).mkdir(parents=True)
    for f in sorted((HERE / "s0_dryrun" / "specs").glob("spec_*.json")):
        shutil.copyfile(f, root / SPEC_REL / f.name)
    (root / "docs").mkdir()
    (root / "docs" / "DECISION_LOG.md").write_text(f"# log\n\n| ID | Decision |\n|---|---|\n{APPROVED}\n{UNRELATED}\n")
    _git(root, "init", "-q", "-b", "work")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "fake checkout")
    freeze = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    _log(root, SIGNED.replace("SHA", freeze))
    proc = tmp_path / "proc"
    (proc / "4242").mkdir(parents=True)
    (proc / "4242" / "cmdline").write_bytes(b"python\0-u\0train_policy.py\0--runs\0run_py_like\0")
    fake = tmp_path / "fake_compile.py"
    fake.write_text(FAKE_COMPILE)
    arglog = tmp_path / "args.jsonl"
    paths = {"root": root, "proc": proc, "freeze": freeze, "arglog": arglog, "tmp": tmp_path, "fake": fake}
    _fake_cfg(paths)
    e = {"S1_COMPILE_CMD": f"{sys.executable} {fake}", "S1_REPO": str(root), "S1_PROC": str(proc)}
    return e, paths


def _fake_cfg(p, rc: int = 0, dry_fail: bool = False) -> None:
    """Settings of the fake compile command (written beside it; read by it at each call)."""
    p["fake"].with_name("fake_compile.json").write_text(json.dumps({"arglog": str(p["arglog"]), "rc": rc,
                                                                     "dry_fail": dry_fail}))


def _launch(args, env_extra, drop=()):
    e = {k: v for k, v in os.environ.items() if not k.startswith("S1_")}
    e.update(env_extra)
    for k in drop:
        e.pop(k, None)
    return subprocess.run(["bash", str(LAUNCHER), *args], capture_output=True, text=True, env=e, timeout=120)


def _ok_args(p):
    return ["--approval", "P-901", "--confirm-compile", str(p["tmp"] / "out")]


def _assert_refused(r, p, needle):
    assert r.returncode == 2, (r.returncode, r.stdout, r.stderr)
    assert "s1_compile REFUSED" in r.stderr and needle in r.stderr, r.stderr
    assert not (p["tmp"] / "out").exists()                       # a refusal writes nothing
    assert not p["arglog"].exists() or "--confirm-compile" not in p["arglog"].read_text()


def test_pinned_spec_hashes_match_committed_specs():
    text = LAUNCHER.read_text(encoding="utf-8")
    block = text.split('SPECS_SHA256="', 1)[1].split('"', 1)[0]
    pinned = dict(line.split() for line in block.strip().splitlines())
    files = sorted((HERE / "s0_dryrun" / "specs").glob("spec_*.json"))
    assert len(pinned) == len(files) == 12 and {"spec_880020.json", "spec_880021.json"} <= set(pinned)      # ten short, two long (draft v3.1 §4.1)
    for f in files:
        assert pinned[f.name] == hashlib.sha256(f.read_bytes()).hexdigest()


def test_happy_path_fake_compile(env):
    e, p = env
    r = _launch(_ok_args(p), e)
    assert r.returncode == 0, r.stderr
    calls = [json.loads(x) for x in p["arglog"].read_text().splitlines()]
    assert len(calls) == 2 and "--dry-run" in calls[0]["argv"] and "--confirm-compile" in calls[1]["argv"]
    real = calls[1]["argv"]
    assert real[real.index("--workers") + 1] == "3" and "--allow-concurrent" not in real
    specs = real[real.index("--specs") + 1].split(",")
    assert [Path(s).name for s in specs] == [*(f"spec_93800{i}.json" for i in range(10)), "spec_880020.json", "spec_880021.json"]
    out = (p["tmp"] / "out").resolve()
    assert real[real.index("--keep") + 1] == str(out / "plans")
    assert real[real.index("--out") + 1] == str(out / "summary.json")
    assert calls[1]["cwd"] == str(p["root"]) and calls[1]["pythonpath"] == str(p["root"] / "src")
    assert calls[1]["omp"] == "1"
    log = (out / "s1_compile.log").read_text()
    assert "approval=P-901 source=HEAD:docs/DECISION_LOG.md (committed)" in log
    assert "COMPILED_OK 10 / 10 (fake)" in log                      # through run_logged
    assert "fake=1" in log and "exit=0" in log and log.count("S1_COMPILE spec ") == 12
    assert "g4_signoff=HEAD:docs/DECISION_LOG.md freeze_commit=" in log


def test_compile_failure_and_refusal_exit_codes(env):
    e, p = env
    _fake_cfg(p, rc=1)
    r = _launch(_ok_args(p), e)
    assert r.returncode == 1
    shutil.rmtree(p["tmp"] / "out")
    _fake_cfg(p, rc=3)
    r = _launch(_ok_args(p), e)
    assert r.returncode == 3


def test_refuses_without_confirm(env):
    e, p = env
    _assert_refused(_launch(["--approval", "P-901", str(p["tmp"] / "out")], e), p, "--confirm-compile")
    _assert_refused(_launch(["--approval", "P-901", "--confirm-compile"], e), p, "usage")


@pytest.mark.parametrize("args,needle", [
    ([], "no --approval"),
    (["--approval", "901"], "not a decision-log id"),
    (["--approval", "P-901; rm -rf x"], "not a decision-log id"),
    (["--approval", "P-999"], "is not a row"),
    (["--approval", "P-90"], "is not a row"),                       # prefix of P-901 is not P-901
    (["--approval", "P-902"], "does not mention G6"),
])
def test_refuses_without_approval_row(env, args, needle):
    e, p = env
    _assert_refused(_launch([*args, "--confirm-compile", str(p["tmp"] / "out")], e), p, needle)


def test_a_row_that_stands_only_on_main_or_only_in_the_working_copy_does_not_count(env):
    e, p = env
    root = p["root"]
    _git(root, "checkout", "-q", "-b", "main")
    log = root / "docs" / "DECISION_LOG.md"
    log.write_text(log.read_text() + "| P-906 | **G6: S1 compile approved on main** | **APPROVED (USER DECISION 2027-01-01)** |\n")
    _git(root, "commit", "-q", "-am", "approval on main")
    _git(root, "checkout", "-q", "work")                            # the checkout's own log lacks P-906
    assert "P-906" not in log.read_text()
    ask = lambda: _launch(["--approval", "P-906", "--confirm-compile", str(p["tmp"] / "out")], e)  # noqa: E731
    _assert_refused(ask(), p, "is not a row of the committed")                   # one log for every question: the one this launch runs with (review F1)
    text = log.read_text()
    log.write_text(text + "| P-906 | **G6: S1 compile approved** | **APPROVED (USER DECISION 2027-01-01)** |\n")
    _assert_refused(ask(), p, "is not a row of the committed")
    _git(root, "commit", "-q", "-am", "the same row, committed here")
    r = ask()
    assert r.returncode == 0, r.stderr


def test_a_sign_off_changed_here_is_not_found_again_on_main(env):
    """Review F1, with the whole launcher: main still holds the untouched row."""
    e, p = env
    root = p["root"]
    _git(root, "branch", "-f", "main")
    good = (root / "docs" / "DECISION_LOG.md").read_text()
    assert "with the limitations" in good
    (root / "docs" / "DECISION_LOG.md").write_text(good.replace("with the limitations", "(void) with the limitations"))
    _git(root, "commit", "-q", "-am", "sign-off taken back in its own row")
    _assert_refused(_launch(_ok_args(p), e), p, "G4 is not signed off")


@pytest.mark.parametrize("row", [None, "| P-903 | **G4 not signed off; freeze commit `SHA`** |", "| P-903 | **G4 signed off** |",
                                 "| P-903 | **G4: PR3 passed; freeze commit `SHA`** |"])
def test_refuses_without_a_g4_signoff_row(env, row):
    e, p = env
    (p["tmp"] / "PILOT_DONE").write_text("DONE\n")                # proves nothing
    _log(p["root"], *([row.replace("SHA", p["freeze"])] if row else ["| P-904 | other |"]))
    _assert_refused(_launch(_ok_args(p), e), p, "G4 is not signed off")


def test_signoff_must_be_committed_exist_and_stand(env):
    e, p = env
    _log(p["root"], "| P-904 | other |")
    log = p["root"] / "docs" / "DECISION_LOG.md"
    log.write_text(log.read_text() + SIGNED.replace("SHA", p["freeze"]) + "\n")
    _assert_refused(_launch(_ok_args(p), e), p, "G4 is not signed off")      # working copy only
    _log(p["root"], SIGNED.replace("SHA", "a" * 40))
    _assert_refused(_launch(_ok_args(p), e), p, "does not exist")
    _log(p["root"], SIGNED.replace("SHA", p["freeze"]).replace("| **G4", "| WITHDRAWN **G4"))      # in its own row: refused
    _assert_refused(_launch(_ok_args(p), e), p, "G4 is not signed off")
    _log(p["root"], SIGNED.replace("SHA", p["freeze"]), "| P-905 | G4 sign-off withdrawn |")          # in another row: a warning only
    r = _launch(_ok_args(p), e)
    assert "WARNING: row P-905" in r.stderr and "G4 is not signed off" not in r.stderr


@pytest.mark.parametrize("mark", ["E9_SCORED_G4_RESULTS", "D49_G6_RESULTS"])
def test_refuses_while_a_worker_of_a_dead_runner_lives(env, mark):
    e, p = env
    (p["proc"] / "778").mkdir()
    (p["proc"] / "778" / "cmdline").write_bytes(b"python\0-c\0from multiprocessing.spawn import spawn_main\0")
    (p["proc"] / "778" / "environ").write_bytes(b"HOME=/h\0" + mark.encode() + b"=/x/results\0")
    _assert_refused(_launch(_ok_args(p), e), p, "778: worker of a G4 or G6 runner")


@pytest.mark.parametrize("cmd", [
    b"/home/u/.venvs/r/bin/python\0-u\0experiments/D28_g4_planner/seq_tour.py\0--seed\x0028151\0",
    b"python\0-u\0experiments/E9_scored_g4/run.py\0smoke\0--trials\0t.json\0",
    b"python\0run.py\0",
    b"bash\0experiments/E9_scored_g4/pilot_r2/run_pilot.sh\0",
    b"python\0-B\0experiments/D28_g4_planner/compile_batch.py\0--n\x0012\0",
    b"python\0experiments/D41_rca_replay/replay.py\0R3\0",
    b"python\0experiments/D12_turn_stall/d12_replay.py\0",
    b"python\0experiments/D45_drop_injection/inject.py\0--trial\x003\0",
    b"bash\0experiments/D45_drop_injection/run_stage0.sh\0",
    b"python\0experiments/E9_scored_g4/plan_provenance.py\0",
    b"python\0experiments/D49_g6_offline/g6_compile.py\0--confirm-compile\0",
    b"python\0experiments/D49_g6_offline/g6_exec.py\0run\0",
    b"bash\0experiments/D49_g6_offline/c13_probe.sh\0--confirm-probe\0o\0",
])
def test_refuses_while_a_job_runs(env, cmd):
    e, p = env
    (p["proc"] / "777").mkdir()
    (p["proc"] / "777" / "cmdline").write_bytes(cmd)
    _assert_refused(_launch(_ok_args(p), e), p, "777: ")


def test_unrelated_processes_do_not_block(env):
    e, p = env
    for i, c in enumerate([b"python\0-m\0pytest\0experiments/D49_g6_offline\0", b"vim\0rerun.py.txt\0",
                           b"python\0my_run.py\0", b"bash\0experiments/D49_g6_offline/s1_compile.sh\0"]):
        (p["proc"] / str(900 + i)).mkdir()
        (p["proc"] / str(900 + i) / "cmdline").write_bytes(c)
    (p["proc"] / "950").mkdir()                                     # a process that vanished (no cmdline)
    r = _launch(_ok_args(p), e)
    assert r.returncode == 0, r.stderr


def test_refuses_on_dirty_tree(env):
    e, p = env
    spec = p["root"] / SPEC_REL / "spec_938000.json"
    spec.write_bytes(spec.read_bytes() + b" ")
    _assert_refused(_launch(_ok_args(p), e), p, "not clean")
    _git(p["root"], "checkout", "--", str(spec))
    (p["root"] / "stray.txt").write_text("x")                      # untracked counts as dirty
    _assert_refused(_launch(_ok_args(p), e), p, "not clean")


def test_refuses_without_readable_git(env, tmp_path):
    e, p = env
    shutil.rmtree(p["root"] / ".git")
    r = _launch(_ok_args(p), e)
    _assert_refused(r, p, "cannot read the git state")
    assert "not a git repository" in r.stderr                    # git's own error is shown, not hidden


def test_refuses_changed_spec_even_when_committed(env):
    e, p = env
    spec = p["root"] / SPEC_REL / "spec_938004.json"
    spec.write_bytes(spec.read_bytes().replace(b"\n", b"\n ", 1))
    _git(p["root"], "commit", "-q", "-am", "edit a spec")
    _assert_refused(_launch(_ok_args(p), e), p, "spec_938004.json has SHA-256")
    spec.unlink()
    _git(p["root"], "commit", "-q", "-am", "drop a spec")
    _assert_refused(_launch(_ok_args(p), e), p, "spec_938004.json not found")


def test_refuses_non_empty_outdir(env):
    e, p = env
    (p["tmp"] / "out").mkdir()
    (p["tmp"] / "out" / "x").write_text("x")
    r = _launch(_ok_args(p), e)
    assert r.returncode == 2 and "not an empty (readable) folder" in r.stderr
    assert not p["arglog"].exists()


def test_refuses_when_dry_run_reports_a_problem(env):
    e, p = env
    _fake_cfg(p, dry_fail=True)
    _assert_refused(_launch(_ok_args(p), e), p, "PROBLEM seed 938003")


@pytest.mark.parametrize("var", ["S1_REPO", "S1_PROC"])
def test_test_overrides_refused_in_real_mode(env, var):
    e, p = env
    r = _launch(_ok_args(p), {var: e[var]})                        # no S1_COMPILE_CMD: real mode
    _assert_refused(r, p, f"{var} is a test-only override")


@pytest.mark.parametrize("row,needle", [
    ("| P-904 | **G6: S1 compile**, to be approved by the user | **OPEN** |", "is not an approval"),
    ("| P-904 | **G6: S1 compile** | **REFUSED** |", "does not say approved"),
    ("| P-904 | **G6: S1 compile approved** | **APPROVED (USER STANDING APPROVAL, P-214)** |", "is not an approval"),
    ("| P-904 | **G6: S1 compile approved** | **APPROVED** |", "own yes"), ("| P-904 | **G6: S1 compile approved** |", "own yes"),
    ("| P-904 | **G6: S1 compile approved** | **APPROVED (USER DECISION 2027-01-01) if PR3 passes** |", "own yes"),
    ("| P-904 | **G6: S1 compile approved** | **APPROVED** |\n| P-904 | **G6: S1 compile** | **REFUSED** |", "more than one row")])
def test_refuses_a_loose_or_doubled_approval_row(env, row, needle):
    """Closing check of 2026-12-24: the row must be a plain approval, and the only one with its number."""
    e, p = env
    _log(p["root"], SIGNED.replace("SHA", p["freeze"]), row)
    _assert_refused(_launch(["--approval", "P-904", "--confirm-compile", str(p["tmp"] / "out")], e), p, needle)
