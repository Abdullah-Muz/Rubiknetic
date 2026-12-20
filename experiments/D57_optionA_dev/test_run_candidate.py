"""run_candidate.sh with stand-ins (RC_TEST=1): job lists, refusals, the one-job and memory guards, resumability.
Nothing here starts MuJoCo: RC_PY is a fake python (bash) that logs its arguments."""
from __future__ import annotations

import os
import stat
import subprocess
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "run_candidate.sh"

FAKEPY = """#!/bin/bash
echo "$*" >> "$FAKE_LOG"
for a in "$@"; do
  [ -n "${FAKE_FAIL:-}" ] && [[ "$a" == *"$FAKE_FAIL"* ]] && exit 1
  [ -n "${FAKE_SLEEP:-}" ] && [[ "$a" == *"$FAKE_SLEEP"* ]] && sleep 6
  [ -n "${FAKE_TOUCH:-}" ] && [[ "$a" == *"$FAKE_TOUCH"* ]] && touch "$RC_PR2DIR/new_file"
done
exit 0
"""


def _exe(p: Path, text: str) -> str:
    p.write_text(text, encoding="utf-8")
    p.chmod(p.stat().st_mode | stat.S_IEXEC)
    return str(p)


@pytest.fixture
def env(tmp_path):
    e9 = tmp_path / "E9_scored_g4"
    pr2 = e9 / "pilot_r2"
    pr2.mkdir(parents=True)
    wt = tmp_path / "wt"
    for rel in ("third_party_cad/robot/generated/xarm7_g2_1305+.xml",
                "experiments/D8_alignment/results/tables/tilt_4x2_1.19T_s1_r8_h1.5_q16x48.npz"):
        (wt / rel).parent.mkdir(parents=True, exist_ok=True)
        (wt / rel).write_text("x", encoding="utf-8")
    proc = tmp_path / "proc"
    proc.mkdir()
    ps_file = tmp_path / "ps.txt"
    ps_file.write_text("PID PPID ARGS\n1 0 init\n", encoding="utf-8")
    free_file, freem_file = tmp_path / "free.txt", tmp_path / "freem.txt"
    free_file.write_text("Mem: 14 4 5 0 4 9\n", encoding="utf-8")
    freem_file.write_text("Mem: 14000 4000 5000 0 4000 9000\n", encoding="utf-8")
    e = dict(os.environ)
    e.update({"RC_TEST": "1", "RC_OUT": str(tmp_path / "out"), "RC_PR2DIR": str(pr2), "RC_WT": str(wt),
              "RC_PROC": str(proc), "RC_PY": _exe(tmp_path / "fakepy", FAKEPY),
              "RC_PS": _exe(tmp_path / "fakeps", f"#!/bin/bash\ncat {ps_file}\n"),
              "RC_FREE": _exe(tmp_path / "fakefree", f"#!/bin/bash\necho total\ncat {free_file}\n"),
              "RC_FREE_M": _exe(tmp_path / "fakefreem", f"#!/bin/bash\necho total\ncat {freem_file}\n"),
              "FAKE_LOG": str(tmp_path / "calls.log"), "RC_POLL_S": "1", "RC_WATCH_S": "1"})
    e["_paths"] = str(tmp_path)
    return e


def run(env, *args, **kw):
    e = {k: v for k, v in env.items() if k != "_paths"}
    e.update(kw)
    return subprocess.run(["bash", str(SCRIPT), *args], env=e, capture_output=True, text=True, timeout=120)


def calls(env):
    p = Path(env["FAKE_LOG"])
    return p.read_text(encoding="utf-8").splitlines() if p.exists() else []


def jobs_of(listing: str):
    return [ln.split()[0] for ln in listing.splitlines() if ln.strip()]


def test_list_a2_order_and_commands(env):
    r = run(env, "--candidate", "A2", "--param", "mode=ab", "--list")
    assert r.returncode == 0, r.stderr
    j = jobs_of(r.stdout)
    assert j == (["identity", "compile_base"] + [f"off_{s}" for s in range(29875, 29881)]
                 + [f"on_A2_modepab_{s}" for s in range(29875, 29881)] + ["eval_A2_modepab"])
    on = next(ln for ln in r.stdout.splitlines() if ln.startswith("on_A2_modepab_29875"))
    assert "seq_tour_dev.py --candidate A2 --param mode=ab -- --seed 29875 --hold straddle" in on
    assert "/plans/base/seq_529875.json" in on and "OMP_NUM_THREADS=1" in on
    off = next(ln for ln in r.stdout.splitlines() if ln.startswith("off_29876"))
    assert "D28_g4_planner/seq_tour.py --seed 29876 --hold c1" in off and "--tag off" in off


def test_list_a5_and_a3p(env):
    r = run(env, "--candidate", "A5", "--variant", "y2x2", "--n", "2", "--stop-after", "4", "--list")
    j = jobs_of(r.stdout)
    assert j[:4] == ["identity", "coverage_A5_y2x2", "compile_base", "compile_A5_y2x2"]
    on = next(ln for ln in r.stdout.splitlines() if ln.startswith("on_A5_y2x2_29876"))
    assert "--candidate off --" in on and "/plans/A5_y2x2/seq_529876.json" in on and "--stop-after 4" in on
    assert "/D1_sa4/" in on                                      # never shares an OFF baseline with a full run
    r = run(env, "--candidate", "A3p", "--variant", "tienew", "--param", "sides=AB", "--param", "qcage=0.30",
            "--n", "1", "--list")
    on = next(ln for ln in r.stdout.splitlines() if ln.startswith("on_A3p_tienew_pilot"))
    assert "--candidate A1 --param sides=AB --param qcage=0.30" in on and "/plans/A3p_tienew_pilot/" in on


@pytest.mark.parametrize("args", [
    ["--candidate", "A9"], ["--candidate", "A5"], ["--candidate", "A5", "--variant", "y2", "--param", "mode=b"],
    ["--candidate", "off", "--param", "mode=b"], ["--candidate", "A2", "--param", "mode=b", "--block", "A1S"],
    ["--candidate", "A2", "--param", "mode;rm"], ["--candidate", "A2", "--n", "x"], ["--candidate", "A2", "--block", "D9"],
    ["--candidate", "A2", "--variant", "y2"], ["--candidate", "A3p", "--variant", "base"],
])
def test_refusals(env, args):
    r = run(env, *args, "--list")
    assert r.returncode == 2, r.stdout + r.stderr


def test_test_mode_refuses_real_paths(env):
    r = run(env, "--candidate", "off", "--list", RC_OUT="/mnt/c/dev/Rubiknetic_wt_optA/out")
    assert r.returncode == 2 and "test mode" in r.stderr


def test_full_fake_run_then_resume(env):
    r = run(env, "--candidate", "A4", "--param", "scope=x_only", "--n", "2")
    assert r.returncode == 0, r.stdout + r.stderr
    out = Path(env["RC_OUT"]) / "D1"
    for j in ["identity", "compile_base", "off_29875", "off_29876", "on_A4_scopepx_only_29875",
              "on_A4_scopepx_only_29876", "eval_A4_scopepx_only"]:
        assert (out / f"{j}.ok").exists(), j
    c = calls(env)
    assert "flag_off_identity.py" in c[0] and "compile --candidate off --seeds 29875,29876" in c[1]
    assert "dev_eval.py --candidate A4" in c[-1] and len(c) == 7
    r = run(env, "--candidate", "A4", "--param", "scope=x_only", "--n", "2")
    assert r.returncode == 0 and len(calls(env)) == 7 and "SKIP" in r.stdout
    # the OFF baseline is shared: another candidate on the same block skips identity, compile_base and off_*
    r = run(env, "--candidate", "A2", "--param", "mode=b", "--n", "2")
    assert r.returncode == 0 and len(calls(env)) == 10


def test_failure_stops_and_needs_retry(env):
    r = run(env, "--candidate", "A2", "--param", "mode=b", "--n", "2", FAKE_FAIL="seq_tour.py")
    assert r.returncode == 1
    out = Path(env["RC_OUT"]) / "D1"
    assert (out / "off_29875.failed").exists() and not (out / "off_29876.ok").exists()
    assert not any("seq_tour_dev" in c for c in calls(env))
    r = run(env, "--candidate", "A2", "--param", "mode=b", "--n", "2")
    assert r.returncode == 2 and "retry-failed" in r.stderr
    r = run(env, "--candidate", "A2", "--param", "mode=b", "--n", "2", "--retry-failed")
    assert r.returncode == 0, r.stdout + r.stderr


@pytest.mark.parametrize("what", ["ps", "free", "maps"])
def test_one_job_and_memory_gates(env, what):
    base = Path(env["_paths"])
    if what == "ps":
        (base / "ps.txt").write_text("PID PPID ARGS\n77 1 python -B seq_tour.py --seed 28151\n", encoding="utf-8")
    elif what == "free":
        (base / "free.txt").write_text("Mem: 14 12 1 0 1 4\n", encoding="utf-8")
    else:
        (Path(env["RC_PROC"]) / "4242").mkdir()
        (Path(env["RC_PROC"]) / "4242" / "maps").write_text("7f00 r-xp /usr/lib/libmujoco.so.3\n", encoding="utf-8")
    r = run(env, "--candidate", "off", "--n", "1")
    assert r.returncode == 2 and "compile_base not started" in r.stderr, r.stderr
    c = calls(env)
    assert len(c) == 1 and "flag_off_identity" in c[0]            # the offline identity check is not gated


def test_memory_watchdog_stops_a_job(env):
    Path(env["_paths"], "freem.txt").write_text("Mem: 14000 13000 500 0 500 1000\n", encoding="utf-8")
    r = run(env, "--candidate", "off", "--n", "1", FAKE_SLEEP="compile")
    assert r.returncode == 1
    f = (Path(env["RC_OUT"]) / "D1" / "compile_base.failed").read_text(encoding="utf-8")
    assert "memory guard" in f


def test_pilot_r2_write_fails_the_job(env):
    r = run(env, "--candidate", "off", "--n", "1", FAKE_TOUCH="compile")
    assert r.returncode == 1
    assert "newer than the start" in (Path(env["RC_OUT"]) / "D1" / "compile_base.failed").read_text(encoding="utf-8")


def test_output_under_e9_and_missing_model_refused(env):
    e9 = Path(env["RC_PR2DIR"]).parent
    r = run(env, "--candidate", "off", "--n", "1", RC_OUT=str(e9 / "d57"))
    assert r.returncode == 2 and "under" in r.stderr
    Path(env["RC_WT"], "third_party_cad/robot/generated/xarm7_g2_1305+.xml").unlink()
    r = run(env, "--candidate", "off", "--n", "1")
    assert r.returncode == 2 and "robot model" in r.stderr


def test_lock_refuses_a_second_launcher(env):
    out = Path(env["RC_OUT"]) / "D1"
    out.mkdir(parents=True)
    holder = subprocess.Popen(["flock", str(out / ".lock"), "sleep", "5"])
    try:
        import time
        time.sleep(0.5)
        r = run(env, "--candidate", "off", "--n", "1")
        assert r.returncode == 2 and "holds" in r.stderr
    finally:
        holder.kill()
        holder.wait()
