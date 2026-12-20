"""run_candidate.sh with stand-ins (RC_TEST=1): job lists, refusals, the one-job and memory guards, resumability;
revision 1: the machine-wide lock (M4), process pattern and own-tree exclusion (M4), code version per job (M7), the D2
rule (M5), the A4 sweep on A1S (M1), the pilot_r2 / manifest start checks (m3, m12).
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
prev=
for a in "$@"; do
  [ -n "${FAKE_FAIL:-}" ] && [[ "$a" == *"$FAKE_FAIL"* ]] && exit 1
  [ -n "${FAKE_SLEEP:-}" ] && [[ "$a" == *"$FAKE_SLEEP"* ]] && sleep 6
  [ -n "${FAKE_TOUCH:-}" ] && [[ "$a" == *"$FAKE_TOUCH"* ]] && touch "$RC_PR2DIR/new_file"
  [ "$prev" = "--txt" ] && printf "${FAKE_STOPS:-}" > "$a"
  prev=$a
done
exit 0
"""
# ps stand-in: the real ancestry of the fake itself (neutral arguments), then the fake's own pid with launcher-like
# arguments (a process of the launcher's own tree: must never block), then the extra lines of ps.txt
FAKEPS = """#!/bin/bash
echo "PID PPID ARGS"
p=$$
while [ "$p" -gt 1 ]; do
  pp=$(sed 's/.*) //' /proc/$p/stat | awk '{print $2}')
  echo "$p $pp chain"
  p=$pp
done
echo "$$ $PPID bash /x/experiments/D57_optionA_dev/run_candidate.sh --candidate off"
cat "$PS_EXTRA"
"""
CODE_FILES = ["experiments/D57_optionA_dev/" + f for f in
              ("flag_off_identity.py", "dev_compile.py", "dev_seeds.py", "sweep.py", "opta_hooks.py", "seq_tour_dev.py",
               "dev_eval.py")] + ["experiments/D51_pr2_rca/py_blobs_2276c24.tsv",
                                  "experiments/D28_g4_planner/seq_tour.py",
                                  "experiments/D52_receive_squaring/a2_match.py"]
ARTIFACTS = ["third_party_cad/robot/generated/xarm7_g2_1305+.xml",
             "third_party_cad/robot/generated/xarm7_g2_1305+_gripper_calibration.json",
             "experiments/D8_alignment/results/tables/tilt_4x2_1.19T_s1_r8_h1.5_q16x48.npz"]


def _exe(p: Path, text: str) -> str:
    p.write_text(text, encoding="utf-8")
    p.chmod(p.stat().st_mode | stat.S_IEXEC)
    return str(p)


@pytest.fixture
def env(tmp_path):
    e9 = tmp_path / "E9_scored_g4"
    pr2 = e9 / "pilot_r2"
    (pr2 / "run" / "results").mkdir(parents=True)
    (pr2 / "run" / "results" / "MANIFEST.json").write_text('{"artifacts": {}}', encoding="utf-8")
    wt, code = tmp_path / "wt", tmp_path / "code"
    for root, rels in ((wt, ARTIFACTS), (code, CODE_FILES)):
        for rel in rels:
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text("x " + rel, encoding="utf-8")
    qlock = tmp_path / "d51_queue" / ".lock"
    qlock.parent.mkdir()
    qlock.write_text("", encoding="utf-8")
    proc = tmp_path / "proc"
    proc.mkdir()
    ps_file = tmp_path / "ps.txt"
    ps_file.write_text("1 0 init\n", encoding="utf-8")
    free_file, freem_file = tmp_path / "free.txt", tmp_path / "freem.txt"
    free_file.write_text("Mem: 14 4 5 0 4 9\n", encoding="utf-8")
    freem_file.write_text("Mem: 14000 4000 5000 0 4000 9000\n", encoding="utf-8")
    e = dict(os.environ)
    e.update({"RC_TEST": "1", "RC_OUT": str(tmp_path / "out"), "RC_PR2DIR": str(pr2), "RC_WT": str(wt),
              "RC_PROC": str(proc), "RC_PY": _exe(tmp_path / "fakepy", FAKEPY),
              "RC_PS": _exe(tmp_path / "fakeps", FAKEPS), "PS_EXTRA": str(ps_file),
              "RC_GLOBAL_LOCK": str(qlock), "RC_CODE_ROOT": str(code),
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
    ["--candidate", "A4", "--param", "scope=x_only", "--block", "A1S"],                    # M1: needs the a4 stop
    ["--candidate", "A4", "--param", "scope=all", "--block", "A1S", "--stop-after", "a4:x_only"],
    ["--candidate", "A2", "--param", "mode=b", "--block", "A1S", "--stop-after", "a4:x_only"],
    ["--candidate", "off", "--block", "D1", "--stop-after", "a4:x_only"],
    ["--candidate", "off", "--stop-after", "a4:y"], ["--candidate", "A5", "--variant", "y2", "--block", "A1S"],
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
    assert r.returncode == 0 and len(calls(env)) == 8 and "SKIP" in r.stdout     # identity re-runs at every launch
    assert "flag_off_identity.py" in calls(env)[7]
    # the OFF baseline is shared: another candidate on the same block skips compile_base and off_*
    r = run(env, "--candidate", "A2", "--param", "mode=b", "--n", "2")
    assert r.returncode == 0 and len(calls(env)) == 12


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


# ---- revision 1 ------------------------------------------------------------------------------------------------------
def test_global_lock_absent_or_held_refuses(env):
    """M4: the machine-wide lock is the D51 queue's lock file; absent -> refused at start, held -> no heavy job."""
    lock = Path(env["RC_GLOBAL_LOCK"])
    lock.unlink()
    r = run(env, "--candidate", "off", "--n", "1")
    assert r.returncode == 2 and "machine-wide lock file absent" in r.stderr and not calls(env)
    assert not lock.exists()                                       # never created by the launcher
    lock.write_text("", encoding="utf-8")
    holder = subprocess.Popen(["flock", str(lock), "sleep", "8"])  # as after_pilot_queue.sh holds it for its whole run
    try:
        import time
        time.sleep(0.5)
        r = run(env, "--candidate", "off", "--n", "1")
        assert r.returncode == 2 and "compile_base not started" in r.stderr and "machine-wide lock" in r.stderr
        c = calls(env)
        assert len(c) == 1 and "flag_off_identity" in c[0]         # offline jobs are not gated
    finally:
        holder.kill()
        holder.wait()


def test_global_lock_held_during_heavy_job_and_released_after(env):
    import time
    e = {k: v for k, v in env.items() if k != "_paths"}
    e["FAKE_SLEEP"] = "compile"
    p = subprocess.Popen(["bash", str(SCRIPT), "--candidate", "off", "--n", "1"], env=e,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        held = False
        for _ in range(40):                                        # while compile_base sleeps
            time.sleep(0.25)
            if subprocess.run(["flock", "-n", env["RC_GLOBAL_LOCK"], "true"]).returncode != 0:
                held = True
                break
        assert held, "the launcher did not hold the machine-wide lock during a heavy job"
        out, err = p.communicate(timeout=60)
        assert p.returncode == 0, out + err
    finally:
        if p.poll() is None:
            p.kill()
    assert subprocess.run(["flock", "-n", env["RC_GLOBAL_LOCK"], "true"]).returncode == 0
    assert "machine-wide lock" in run(env, "--candidate", "off", "--n", "1", "--dry-run").stdout


@pytest.mark.parametrize("line", [
    "4242 1 bash /mnt/c/dev/x/experiments/D57_optionA_dev/run_candidate.sh --candidate A2",
    "4243 1 bash /mnt/c/dev/Rubiknetic_wt_pr2_rca/tools/after_pilot_queue.sh --review-order",
    "4244 1 bash experiments/D51_pr2_rca/option_tests/option_test.sh a2_s28153_ab",
    "4245 1 python -B experiments/D51_pr2_rca/replay_pr2_t2.py --seed 28153",
    "4246 1 python -B experiments/D51_pr2_rca/x_t18_variants.py x4",
])
def test_queue_and_replay_processes_block(env, line):
    """M4: the queues, other launchers and every D51 replay script are in the process pattern."""
    Path(env["PS_EXTRA"]).write_text(line + "\n", encoding="utf-8")
    r = run(env, "--candidate", "off", "--n", "1")
    assert r.returncode == 2 and "compile_base not started" in r.stderr, r.stderr


def test_own_process_tree_never_blocks(env):
    """M4: the fake ps always lists a launcher-like process of the launcher's own tree; a run still passes."""
    r = run(env, "--candidate", "off", "--n", "1", "--dry-run")
    assert "machine ready" in r.stdout, r.stdout + r.stderr


def test_start_checks_pilot_r2_and_manifest(env):
    """m3 / m12: the pilot_r2 folder and the PR2 manifest must exist."""
    man = Path(env["RC_PR2DIR"]) / "run" / "results" / "MANIFEST.json"
    man.unlink()
    r = run(env, "--candidate", "off", "--n", "1")
    assert r.returncode == 2 and "manifest" in r.stderr
    import shutil
    shutil.rmtree(env["RC_PR2DIR"])
    r = run(env, "--candidate", "off", "--n", "1")
    assert r.returncode == 2 and "pilot_r2 folder not found" in r.stderr


def test_identity_passes_the_manifest(env):
    r = run(env, "--candidate", "off", "--n", "1", "--list")
    ident = next(ln for ln in r.stdout.splitlines() if ln.startswith("identity"))
    assert "--manifest " + env["RC_PR2DIR"] + "/run/results/MANIFEST.json" in ident


def test_code_version_recorded_and_resume_refused_on_change(env):
    """M7: every .ok has its group's code hash and head; a changed file (code or artifact) refuses the resume."""
    r = run(env, "--candidate", "A4", "--param", "scope=x_only", "--n", "1")
    assert r.returncode == 0, r.stdout + r.stderr
    out = Path(env["RC_OUT"]) / "D1"
    ok = (out / "on_A4_scopepx_only_29875.ok").read_text(encoding="utf-8")
    assert "code_group=on" in ok and "code_sha1=" in ok and "head=" in ok
    code = (out / "on_A4_scopepx_only_29875.code").read_text(encoding="utf-8")
    assert "opta_hooks.py" in code and "artifact:experiments/D8_alignment" in code
    assert "opta_hooks.py" not in (out / "off_29875.code").read_text(encoding="utf-8")
    hooks = Path(env["RC_CODE_ROOT"]) / "experiments/D57_optionA_dev/opta_hooks.py"
    hooks.write_text("changed", encoding="utf-8")
    r = run(env, "--candidate", "A4", "--param", "scope=x_only", "--n", "1")
    assert r.returncode == 2 and "code or artifacts changed since on_A4" in r.stderr and "opta_hooks.py" in r.stderr
    r = run(env, "--candidate", "off", "--n", "1")                # OFF does not depend on the hooks: resumes
    assert r.returncode == 0, r.stderr
    Path(env["RC_WT"], ARTIFACTS[2]).write_text("other table", encoding="utf-8")
    r = run(env, "--candidate", "off", "--n", "1")
    assert r.returncode == 2 and "artifact:experiments/D8_alignment" in r.stderr


def test_record_without_code_version_refused(env):
    out = Path(env["RC_OUT"]) / "D1"
    out.mkdir(parents=True)
    (out / "compile_base.ok").write_text("job=compile_base exit=0 cmd=x\n", encoding="utf-8")
    r = run(env, "--candidate", "off", "--n", "1")
    assert r.returncode == 2 and "no code version" in r.stderr


def _pass_d1(env, label="A2_modepb"):
    r = run(env, "--candidate", "A2", "--param", "mode=b", "--n", "2")
    assert r.returncode == 0, r.stdout + r.stderr
    (Path(env["RC_OUT"]) / "D1" / f"eval_{label}.json").write_text('{\n "verdict": "PASS"\n}', encoding="utf-8")


def test_d2_rule(env):
    """M5: D2 only after a D1 PASS of the same label, with the same ON and eval code (frozen); OFF only after a PASS."""
    r = run(env, "--candidate", "off", "--block", "D2", "--n", "1")
    assert r.returncode == 2 and "D2 rule" in r.stderr
    r = run(env, "--candidate", "A2", "--param", "mode=b", "--block", "D2", "--n", "1")
    assert r.returncode == 2 and "no D1 PASS" in r.stderr
    _pass_d1(env)
    r = run(env, "--candidate", "A2", "--param", "mode=ab", "--block", "D2", "--n", "1")
    assert r.returncode == 2 and "no D1 PASS" in r.stderr           # another label is another candidate
    Path(env["RC_CODE_ROOT"], "experiments/D57_optionA_dev/opta_hooks.py").write_text("tuned", encoding="utf-8")
    r = run(env, "--candidate", "A2", "--param", "mode=b", "--block", "D2", "--n", "1")
    assert r.returncode == 2 and "not frozen" in r.stderr
    Path(env["RC_CODE_ROOT"], "experiments/D57_optionA_dev/opta_hooks.py").write_text(
        "x experiments/D57_optionA_dev/opta_hooks.py", encoding="utf-8")
    r = run(env, "--candidate", "A2", "--param", "mode=b", "--block", "D2", "--n", "1")
    assert r.returncode == 0, r.stdout + r.stderr
    assert any("dev_eval.py --candidate A2" in c and "--seeds 29887 " in c for c in calls(env))


def test_a4_sweep_on_a1s_per_seed_stops(env):
    """M1: A4 on A1S runs the stops job, then each tour with its own stop; a seed without an in-scope turn is left out."""
    r = run(env, "--candidate", "A4", "--param", "scope=x_only", "--block", "A1S", "--stop-after", "a4:x_only",
            "--n", "3", "--list")
    assert r.returncode == 0, r.stderr
    j = jobs_of(r.stdout)
    assert j[:3] == ["identity", "compile_base", "stops_a4x_only"] and "/A1S_a4x_only/" in r.stdout
    r = run(env, "--candidate", "A4", "--param", "scope=x_only", "--block", "A1S", "--stop-after", "a4:x_only",
            "--n", "3", FAKE_STOPS="29881 0\\n29882 2\\n")
    assert r.returncode == 0, r.stdout + r.stderr
    c = calls(env)
    assert any("sweep.py stops" in x and "--scope x_only" in x for x in c)
    assert any("seq_tour.py --seed 29881" in x and x.endswith("--stop-after 0") for x in c)
    assert any("seq_tour_dev.py --candidate A4" in x and "--seed 29882" in x and x.endswith("--stop-after 2") for x in c)
    assert not any("--seed 29883" in x for x in c)                  # left out: no in-scope turn
    assert "left out of the A4 sweep" in (Path(env["RC_OUT"]) / "A1S_a4x_only" / "off_29883.log").read_text("utf-8")
    assert any("dev_eval.py --candidate A4" in x and "--seeds 29881,29882 " in x for x in c)
    r = run(env, "--candidate", "off", "--block", "A1S", "--stop-after", "a4:x_only", "--n", "3", "--list")
    assert r.returncode == 0 and "/A1S_a4x_only/" in r.stdout       # the OFF baseline of the A4 sweep
